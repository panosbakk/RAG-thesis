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
        if isinstance(chunk, dict):
            return (
                chunk.get("source", ""),
                chunk.get("content", ""),
                str(chunk.get("metadata", "")),
            )
        return id(chunk)

    def _normalize_scores(self, score_map):
        if not score_map:
            return {}

        cleaned = {
            key: float(val) if np.isfinite(val) else 0.0
            for key, val in score_map.items()
        }
        values = np.array(list(cleaned.values()), dtype=np.float64)
        min_val = float(np.min(values))
        max_val = float(np.max(values))

        if not np.isfinite(min_val) or not np.isfinite(max_val) or max_val == min_val:
            return {key: 1.0 for key in cleaned}

        span = max_val - min_val
        return {key: (val - min_val) / span for key, val in cleaned.items()}

    def _score_from_bm25(self, query, num_candidates):
        hits = self.bm25_retriever.retrieve(query, top_k=num_candidates)
        score_by_key = {}
        chunk_by_key = {}

        total = max(len(hits), 1)
        for rank, chunk in enumerate(hits):
            key = self._chunk_key(chunk)
            chunk_by_key[key] = chunk
            score_by_key[key] = float(total - rank) / float(total)

        return score_by_key, chunk_by_key

    def _compute_dpr_scores(self, query):
        passage_raw = getattr(self.dpr_retriever, "passage_embeddings", None)
        dpr_chunks = getattr(self.dpr_retriever, "chunks", None)
        if passage_raw is None or not dpr_chunks:
            return None

        encoded = self.dpr_retriever._encode_queries([query])
        if encoded is None or len(encoded) == 0:
            return None

        passage_emb = np.asarray(passage_raw, dtype=np.float32)
        query_emb = np.asarray(encoded[0], dtype=np.float32).reshape(-1)

        if passage_emb.ndim != 2 or passage_emb.shape[0] != len(dpr_chunks):
            return None
        if passage_emb.shape[1] != query_emb.shape[0]:
            return None

        passage_emb = np.nan_to_num(passage_emb, nan=0.0, posinf=0.0, neginf=0.0)
        query_emb = np.nan_to_num(query_emb, nan=0.0, posinf=0.0, neginf=0.0)

        with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
            all_scores = passage_emb @ query_emb

        all_scores = np.nan_to_num(all_scores, nan=0.0, posinf=0.0, neginf=0.0)
        return {
            self._chunk_key(dpr_chunks[idx]): float(all_scores[idx])
            for idx in range(len(dpr_chunks))
        }

    def _score_from_dpr(self, query, num_candidates):
        hits = self.dpr_retriever.retrieve(query, top_k=num_candidates)
        score_by_key = {}
        chunk_by_key = {}

        if not hits:
            return score_by_key, chunk_by_key

        if hasattr(self.dpr_retriever, "_encode_queries"):
            indexed_scores = self._compute_dpr_scores(query)
            if indexed_scores:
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

        bm25_ranked = sorted(bm25_scores.items(), key=lambda item: item[1], reverse=True)
        dpr_ranked = sorted(dpr_scores.items(), key=lambda item: item[1], reverse=True)

        for rank, (key, _) in enumerate(bm25_ranked, start=1):
            fused[key] = fused.get(key, 0.0) + ((1.0 - self.alpha) / (self.rrf_k + rank))

        for rank, (key, _) in enumerate(dpr_ranked, start=1):
            fused[key] = fused.get(key, 0.0) + (self.alpha / (self.rrf_k + rank))

        return fused

    def index(self, chunks):
        self.chunks = list(chunks)
        self.bm25_retriever.index(self.chunks)
        self.dpr_retriever.index(self.chunks)

    def retrieve(self, query, top_k=5):
        if not self.chunks or top_k <= 0:
            return []

        num_candidates = max(top_k * self.candidate_multiplier, top_k)
        bm25_scores, bm25_chunks = self._score_from_bm25(query, num_candidates)
        dpr_scores, dpr_chunks = self._score_from_dpr(query, num_candidates)

        chunk_by_key = {**bm25_chunks, **dpr_chunks}
        fused_scores = self._fuse(bm25_scores, dpr_scores)

        ranked_keys = sorted(fused_scores.items(), key=lambda item: item[1], reverse=True)[:top_k]
        return [chunk_by_key[key] for key, _ in ranked_keys if key in chunk_by_key]