import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

from retrievers.base_retriever import BaseRetriever


class DPRRetriever(BaseRetriever):
    """
    Dense Passage Retrieval (DPR) retriever implementing a dual-encoder
    architecture with inner-product similarity (Karpukhin et al., EMNLP 2020).
    Supports either Hugging Face DPR checkpoints or a pre-built embedder instance.
    """

    def __init__(
        self,
        query_model_name="facebook/dpr-question_encoder-single-nq-base",
        passage_model_name="facebook/dpr-ctx_encoder-single-nq-base",
        max_query_length=64,
        max_passage_length=256,
        batch_size=32,
        normalize=False,
        device=None,
        embedder=None,
    ):
        """
        Initialize the DPR dual-encoder retriever.

        Args:
            query_model_name: Hugging Face model name for the query encoder E_Q.
            passage_model_name: Hugging Face model name for the passage encoder E_P.
            max_query_length: Maximum token length for queries.
            max_passage_length: Maximum token length for formatted passages.
            batch_size: Number of passages encoded per forward pass during indexing.
            normalize: Whether to L2-normalize embeddings before inner product.
            device: Torch device ("cuda", "cpu", or None for auto-detection).
            embedder: Optional pre-built embedder instance (e.g., from embedders package).

        Returns:
            None.
        """
        self.query_model_name = query_model_name
        self.passage_model_name = passage_model_name
        self.max_query_length = max_query_length
        self.max_passage_length = max_passage_length
        self.batch_size = batch_size
        self.normalize = normalize
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.embedder = embedder

        self.query_tokenizer = None
        self.query_encoder = None
        self.passage_tokenizer = None
        self.passage_encoder = None

        if self.embedder is None:
            self.query_tokenizer = AutoTokenizer.from_pretrained(query_model_name)
            self.query_encoder = AutoModel.from_pretrained(query_model_name).to(self.device)
            self.query_encoder.eval()

            self.passage_tokenizer = AutoTokenizer.from_pretrained(passage_model_name)
            self.passage_encoder = AutoModel.from_pretrained(passage_model_name).to(self.device)
            self.passage_encoder.eval()

        self.chunks = []
        self.passage_embeddings = None

    def _format_passage(self, chunk):
        """
        Format a chunk into passage text following the DPR [title] + passage convention.

        Args:
            chunk: Chunk dictionary or raw text string.

        Returns:
            Formatted passage string.
        """
        if not isinstance(chunk, dict):
            return str(chunk)

        content = chunk.get("content", "")
        metadata = chunk.get("metadata") if isinstance(chunk.get("metadata"), dict) else {}
        title = metadata.get("title") or chunk.get("source") or ""

        if title:
            return f"{title}\n{content}".strip()
        return content

    def _normalize_vectors(self, vectors):
        """
        Normalize rows of a 2D array with L2 norm safely.

        Args:
            vectors: 2D numpy array of embeddings.

        Returns:
            L2-normalized float32 2D numpy array.
        """
        arr = np.asarray(vectors, dtype=np.float32)
        if arr.size == 0:
            return arr
        arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        safe_mask = norms > 1e-12
        out = np.zeros_like(arr, dtype=np.float32)
        np.divide(arr, norms, out=out, where=safe_mask)
        return out

    def _encode_with_external_embedder(self, texts, is_query=False):
        """
        Encode texts using the injected external embedder instance.

        Args:
            texts: List of input text strings.
            is_query: Whether texts represent search queries rather than passages.

        Returns:
            2D numpy array of shape (len(texts), dim).
        """
        if is_query and hasattr(self.embedder, "embed_queries"):
            raw = self.embedder.embed_queries(texts)
        elif hasattr(self.embedder, "embed_documents"):
            raw = self.embedder.embed_documents(texts)
        else:
            raw = self.embedder.encode(texts)

        arr = np.asarray(raw, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr[None, :]
        if self.normalize:
            arr = self._normalize_vectors(arr)
        return arr

    def _extract_cls_embedding(self, model, tokenizer, texts, max_length):
        """
        Encode texts using a BERT-style encoder and extract [CLS] representations.

        Args:
            model: Transformer encoder model.
            tokenizer: Corresponding tokenizer.
            texts: List of input strings.
            max_length: Maximum token length per sequence.

        Returns:
            A 2D numpy array of shape (len(texts), hidden_size).
        """
        encoded = tokenizer(
            texts,
            padding=True,
            truncation=True,
            max_length=max_length,
            return_tensors="pt",
        ).to(self.device)

        outputs = model(
            input_ids=encoded["input_ids"],
            attention_mask=encoded["attention_mask"],
        )

        cls_emb = outputs.last_hidden_state[:, 0, :].detach().cpu().numpy().astype(np.float32)
        cls_emb = np.nan_to_num(cls_emb, nan=0.0, posinf=0.0, neginf=0.0)
        if self.normalize:
            cls_emb = self._normalize_vectors(cls_emb)
        return cls_emb

    @torch.no_grad()
    def _encode_queries(self, queries):
        """
        Encode queries through the query encoder E_Q or external embedder.

        Args:
            queries: List of query strings.

        Returns:
            A 2D numpy array of shape (len(queries), hidden_size).
        """
        if self.embedder is not None:
            return self._encode_with_external_embedder(queries, is_query=True)

        return self._extract_cls_embedding(
            model=self.query_encoder,
            tokenizer=self.query_tokenizer,
            texts=queries,
            max_length=self.max_query_length,
        )

    @torch.no_grad()
    def _encode_passages(self, passages):
        """
        Encode passages in batches through the passage encoder E_P or external embedder.

        Args:
            passages: List of formatted passage strings.

        Returns:
            A 2D numpy array of shape (len(passages), hidden_size).
        """
        if self.embedder is not None:
            batches = []
            for start in range(0, len(passages), self.batch_size):
                batch_texts = passages[start : start + self.batch_size]
                batches.append(self._encode_with_external_embedder(batch_texts, is_query=False))
            return np.vstack(batches) if batches else np.empty((0, 1), dtype=np.float32)

        batches = []
        for start in range(0, len(passages), self.batch_size):
            batch_texts = passages[start : start + self.batch_size]
            batch_emb = self._extract_cls_embedding(
                model=self.passage_encoder,
                tokenizer=self.passage_tokenizer,
                texts=batch_texts,
                max_length=self.max_passage_length,
            )
            batches.append(batch_emb)

        return np.vstack(batches)

    def index(self, chunks):
        """
        Index the chunks of your documents.

        Args:
            chunks: The chunks to index.

        Returns:
            None.
        """
        self.chunks = list(chunks)
        if not self.chunks:
            self.passage_embeddings = None
            return

        formatted_passages = [self._format_passage(chunk) for chunk in self.chunks]
        self.passage_embeddings = self._encode_passages(formatted_passages)

    def retrieve(self, query, top_k=5):
        """
        Retrieve the most relevant documents for a given query.

        Args:
            query: The query to search for.
            top_k: The number of documents to return.

        Returns:
            A list of the most relevant documents, in order of relevance.
        """
        if not self.chunks or self.passage_embeddings is None or top_k <= 0:
            return []

        query_emb = np.asarray(self._encode_queries([query])[0], dtype=np.float32)
        passage_emb = np.asarray(self.passage_embeddings, dtype=np.float32)

        query_emb = np.nan_to_num(query_emb, nan=0.0, posinf=0.0, neginf=0.0)
        passage_emb = np.nan_to_num(passage_emb, nan=0.0, posinf=0.0, neginf=0.0)

        with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
            scores = passage_emb @ query_emb

        scores = np.nan_to_num(scores, nan=-np.inf, posinf=np.finfo(np.float32).max, neginf=-np.finfo(np.float32).max)
        top_indices = np.argsort(-scores)[:top_k]
        return [self.chunks[i] for i in top_indices]