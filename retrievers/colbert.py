import string
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer

from retrievers.base_retriever import BaseRetriever


class ColBERTRetriever(BaseRetriever):
    """
    ColBERT retriever implementing Contextualized Late Interaction over BERT
    (Khattab & Zaharia, SIGIR 2020).
    """

    def __init__(
        self,
        model_name="bert-base-uncased",
        dim=128,
        query_maxlen=32,
        doc_maxlen=180,
        mask_punctuation=True,
        device=None,
    ):
        """
        Initialize the ColBERT retriever.

        Args:
            model_name: Pretrained Hugging Face transformer checkpoint name.
            dim: Output embedding dimension per token after linear projection.
            query_maxlen: Fixed query token length N_q (padded with [MASK] tokens).
            doc_maxlen: Maximum document token length before truncation.
            mask_punctuation: Whether to filter punctuation tokens from document embeddings.
            device: Torch device ("cuda", "cpu", or None for auto-detection).
        """
        self.model_name = model_name
        self.dim = dim
        self.query_maxlen = query_maxlen
        self.doc_maxlen = doc_maxlen
        self.mask_punctuation = mask_punctuation
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")

        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.encoder = AutoModel.from_pretrained(model_name).to(self.device)
        self.encoder.eval()

        # Linear projection layer mapping BERT hidden states to dimension m (e.g., 128)
        hidden_size = self.encoder.config.hidden_size
        self.linear = nn.Linear(hidden_size, dim, bias=False).to(self.device)
        self.linear.eval()

        # Special markers [Q] and [D] represented via unused vocab tokens when available
        vocab = self.tokenizer.get_vocab()
        self.q_marker = "[unused0]" if "[unused0]" in vocab else "[Q]"
        self.d_marker = "[unused1]" if "[unused1]" in vocab else "[D]"
        self.mask_token = self.tokenizer.mask_token or "[MASK]"

        self.skiplist = set()
        if self.mask_punctuation:
            self.skiplist = {
                self.tokenizer.convert_tokens_to_ids(symbol)
                for symbol in string.punctuation
                if symbol in vocab
            }

        self.chunks = []
        self.doc_embeddings = []

    def _extract_text(self, chunk):
        """
        Extract text content from a chunk dictionary or string.

        Args:
            chunk: Chunk dictionary or raw text string.

        Returns:
            Text string to encode.
        """
        if isinstance(chunk, dict):
            return chunk.get("content", "")
        return str(chunk)

    @torch.no_grad()
    def _encode_query(self, query):
        """
        Encode a query with [Q] marker and [MASK] augmentation to fixed length N_q.

        Args:
            query: Raw query string.

        Returns:
            A 2D numpy array of L2-normalized query token embeddings of shape (query_maxlen, dim).
        """
        marked_query = f"{self.q_marker} {query.strip()}"
        encoded = self.tokenizer(
            marked_query,
            truncation=True,
            max_length=self.query_maxlen,
            return_tensors="pt",
        )

        input_ids = encoded["input_ids"][0].tolist()
        mask_id = self.tokenizer.mask_token_id

        # Pad remaining positions up to query_maxlen with [MASK] tokens (query augmentation)
        if len(input_ids) < self.query_maxlen and mask_id is not None:
            pad_len = self.query_maxlen - len(input_ids)
            input_ids = input_ids + [mask_id] * pad_len

        input_ids_tensor = torch.tensor([input_ids], device=self.device)
        attention_mask = torch.ones_like(input_ids_tensor)

        outputs = self.encoder(input_ids=input_ids_tensor, attention_mask=attention_mask)
        projected = self.linear(outputs.last_hidden_state)
        normalized = F.normalize(projected, p=2, dim=-1)
        return normalized[0].cpu().numpy()

    @torch.no_grad()
    def _encode_documents(self, texts, batch_size=16):
        """
        Encode a list of document texts into variable-length token embedding matrices.

        Args:
            texts: List of document text strings.
            batch_size: Number of documents encoded per forward pass.

        Returns:
            A list of 2D numpy arrays, each of shape (num_kept_tokens, dim).
        """
        all_doc_matrices = []

        for start in range(0, len(texts), batch_size):
            batch_texts = [f"{self.d_marker} {t.strip()}" for t in texts[start : start + batch_size]]
            encoded = self.tokenizer(
                batch_texts,
                padding=True,
                truncation=True,
                max_length=self.doc_maxlen,
                return_tensors="pt",
            ).to(self.device)

            outputs = self.encoder(
                input_ids=encoded["input_ids"],
                attention_mask=encoded["attention_mask"],
            )
            projected = self.linear(outputs.last_hidden_state)
            normalized = F.normalize(projected, p=2, dim=-1)

            input_ids_cpu = encoded["input_ids"].cpu().tolist()
            attn_cpu = encoded["attention_mask"].cpu().tolist()
            norm_cpu = normalized.cpu().numpy()

            for doc_idx, (ids, mask) in enumerate(zip(input_ids_cpu, attn_cpu)):
                keep_indices = [
                    tok_pos
                    for tok_pos, (tok_id, is_valid) in enumerate(zip(ids, mask))
                    if is_valid == 1 and tok_id not in self.skiplist
                ]
                if not keep_indices:
                    keep_indices = [0]
                all_doc_matrices.append(norm_cpu[doc_idx, keep_indices])

        return all_doc_matrices

    def _max_sim(self, query_matrix, doc_matrix):
        """
        Compute the MaxSim late-interaction relevance score between query and document tokens.

        Args:
            query_matrix: 2D array of shape (query_maxlen, dim).
            doc_matrix: 2D array of shape (num_doc_tokens, dim).

        Returns:
            Scalar MaxSim score.
        """
        sim_matrix = query_matrix @ doc_matrix.T
        return float(np.max(sim_matrix, axis=1).sum())

    def index(self, chunks):
        """
        Index the chunks of your documents.

        Args:
            chunks: The chunks to index.
        """
        self.chunks = list(chunks)
        if not self.chunks:
            self.doc_embeddings = []
            return

        texts = [self._extract_text(chunk) for chunk in self.chunks]
        self.doc_embeddings = self._encode_documents(texts)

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

        query_matrix = self._encode_query(query)
        scores = np.array(
            [self._max_sim(query_matrix, doc_matrix) for doc_matrix in self.doc_embeddings],
            dtype=float,
        )

        top_indices = np.argsort(-scores)[:top_k]
        return [self.chunks[i] for i in top_indices]