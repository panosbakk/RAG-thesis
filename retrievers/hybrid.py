import numpy as np

from retrievers.base_retriever import BaseRetriever


class HybridBM25DPRRetriever(BaseRetriever):
    """
    Hybrid retriever combining lexical (BM25) and dense (DPR) retrieval
    following the hybrid scoring formulation in Karpukhin et al. (EMNLP 2020),
    with optional score normalization or Reciprocal Rank Fusion (RRF).
    """

    def __init__(
        self,
        bm25_retriever,
        dpr_retriever,
        fusion_method="linear",
        alpha=0.5,
        bm25_weight=1.0,
        rrf_k=60,
        candidate_multiplier=2,
    ):
        """
        Initialize the hybrid BM25 + DPR retriever.

        Args:
            bm25_retriever: Lexical retriever instance implementing BaseRetriever.
            dpr_retriever: Dense DPR retriever instance implementing BaseRetriever.
            fusion_method: Score fusion strategy ("linear", "normalized_linear", or "rrf").
            alpha: Weight of DPR vs BM25 in [0.0, 1.0] when fusion_method is "normalized_linear" or "rrf".
            bm25_weight: Multiplier lambda applied to BM25 scores in "linear" mode (as in the DPR paper).
            rrf_k: Rank smoothing constant used when fusion_method is "rrf".
            candidate_multiplier: Factor multiplied by top_k to fetch candidates from each retriever.
        """
        if fusion_method not in {"linear", "normalized_linear", "rrf"}:
            raise ValueError(
                "fusion_method must be one of 'linear', 'normalized_linear', or 'rrf'"
            )
        if not 0.0 <= alpha <= 1.0:
            raise ValueError("alpha must be between 0.0 and 1.0")
        if candidate_multiplier < 1:
            raise ValueError("candidate_multiplier must be at least 1")

        self.bm25_retriever = bm25_retriever
        self.dpr_retriever = dpr_retriever
        self.fusion_method = fusion_method
        self.alpha = alpha
        self.bm25_weight = bm25_weight
        self.rrf_k = rrf_k
        self.candidate_multiplier = candidate_multiplier
        self.chunks = []

    def _chunk_key(self, chunk):
        """
        Build a hashable lookup key for a chunk dictionary or raw value.

        Args:
            chunk: Chunk dictionary or raw object.

        Returns:
            Hashable identifier for matching chunks across retrievers.
        """
        if isinstance(chunk, dict):
            return (
                chunk.get("source", ""),
                chunk.get("content", ""),
                str(chunk.get("metadata", "")),
            )
        return id(chunk)

    def _normalize_scores(self, score_map):
        """
        Min-max normalize a dictionary of chunk scores into [0.0, 1.0].

        Args:
            score_map: Mapping from chunk key to raw relevance score.

        Returns:
            Dictionary with normalized scores in [0.0, 1.0].
        """
        if not score_map:
            return {}

        values = np.array(list(score_map.values()), dtype=float)
        min_val = float(np.min(values))
        max_val = float(np.max(values))

        if max_val == min_val:
            return {key: 1.0 for key in score_map}

        return {
            key: (float(val) - min_val) / (max_val - min_val)
            for key, val in score_map.items()
        }

    def _score_from_bm25(self, query, num_candidates):
        """
        Compute rank-decay scores for BM25 candidates when underlying BM25
        retriever returns ordered chunks without raw score exposure.

        Args:
            query: Search query string.
            num_candidates: Number of top BM25 candidates to retrieve.

        Returns:
            Tuple of (score_by_key, chunk_by_key).
        """
        hits = self.bm25_retriever.retrieve(query, top_k=num_candidates)
        score_by_key = {}
        chunk_by_key = {}

        total = max(len(hits), 1)
        for rank, chunk in enumerate(hits):
            key = self._chunk_key(chunk)
            chunk_by_key[key] = chunk
            # Decreasing score by rank position so higher rank always scores higher
            score_by_key[key] = float(total - rank) / float(total)

        return score_by_key, chunk_by_key

    def _score_from_dpr(self, query, num_candidates):
        """
        Compute inner-product scores (and rank-decay fallback) for DPR candidates.

        Args:
            query: Search query string.
            num_candidates: Number of top DPR candidates to retrieve.

        Returns:
            Tuple of (score_by_key, chunk_by_key).
        """
        hits = self.dpr_retriever.retrieve(query, top_k=num_candidates)
        score_by_key = {}
        chunk_by_key = {}

        if not hits:
            return score_by_key, chunk_by_key

        if hasattr(self.dpr_retriever, "_encode_queries") and getattr(
            self.dpr_retriever, "passage_embeddings", None
        ) is not None:
            query_emb = self.dpr_retriever._encode_queries([query])[0]
            all_scores = self.dpr_retriever.passage_embeddings @ query_emb
            indexed_scores = {
                self._chunk_key(self.dpr_retriever.chunks[idx]): float(all_scores[idx])
                for idx in range(len(self.dpr_retriever.chunks))
            }
            for chunk in hits:
                key = self._chunk_key(chunk)
                chunk_by_key[key] = chunk
                if key in indexed_scores:
                    score_by_key[key] = indexed_scores[key]
            if score_by_key:
                return score_by_key, chunk_by_key

        total = len(hits)
        for rank, chunk in enumerate(hits):
            key = self._chunk_key(chunk)
            chunk_by_key[key] = chunk
            score_by_key[key] = float(total - rank) / float(total)

        return score_by_key, chunk_by_key

    def _fuse(self, bm25_scores, dpr_scores):
        """
        Combine BM25 and DPR scores using the configured fusion strategy.

        Args:
            bm25_scores: Dictionary mapping chunk key to BM25 score.
            dpr_scores: Dictionary mapping chunk key to DPR score.

        Returns:
            Dictionary mapping chunk key to fused relevance score.
        """
        all_keys = set(bm25_scores) | set(dpr_scores)
        fused = {}

        if self.fusion_method == "linear":
            for key in all_keys:
                s_dpr = dpr_scores.get(key, 0.0)
                s_bm25 = bm25_scores.get(key, 0.0)
                fused[key] = s_dpr + (self.bm25_weight * s_bm25)
            return fused

        if self.fusion_method == "normalized_linear":
            norm_bm25 = self._normalize_scores(bm25_scores)
            norm_dpr = self._normalize_scores(dpr_scores)
            for key in all_keys:
                fused[key] = (
                    self.alpha * norm_dpr.get(key, 0.0)
                    + (1.0 - self.alpha) * norm_bm25.get(key, 0.0)
                )
            return fused

        # Reciprocal Rank Fusion (RRF) based on descending score order
        bm25_ranked = sorted(bm25_scores.items(), key=lambda item: item[1], reverse=True)
        dpr_ranked = sorted(dpr_scores.items(), key=lambda item: item[1], reverse=True)

        for rank, (key, _) in enumerate(bm25_ranked, start=1):
            fused[key] = fused.get(key, 0.0) + ((1.0 - self.alpha) / (self.rrf_k + rank))

        for rank, (key, _) in enumerate(dpr_ranked, start=1):
            fused[key] = fused.get(key, 0.0) + (self.alpha / (self.rrf_k + rank))

        return fused

    def index(self, chunks):
        """
        Index the chunks of your documents.

        Args:
            chunks: The chunks to index.
        """
        self.chunks = list(chunks)
        self.bm25_retriever.index(self.chunks)
        self.dpr_retriever.index(self.chunks)

    def retrieve(self, query, top_k=5):
        """
        Retrieve the most relevant documents for a given query.

        Args:
            query: The query to search for.
            top_k: The number of documents to return.

        Returns:
            A list of the most relevant documents, in order of relevance.
        """
        if not self.chunks or top_k <= 0:
            return []

        num_candidates = max(top_k * self.candidate_multiplier, top_k)
        bm25_scores, bm25_chunks = self._score_from_bm25(query, num_candidates)
        dpr_scores, dpr_chunks = self._score_from_dpr(query, num_candidates)

        chunk_by_key = {**bm25_chunks, **dpr_chunks}
        fused_scores = self._fuse(bm25_scores, dpr_scores)

        ranked_keys = sorted(fused_scores.items(), key=lambda item: item[1], reverse=True)[:top_k]
        return [chunk_by_key[key] for key, _ in ranked_keys if key in chunk_by_key]