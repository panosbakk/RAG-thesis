from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np
import torch
import torch.nn.functional as F
from huggingface_hub import hf_hub_download

from .transformer_embedder import TransformerEmbedder


@dataclass
class M3Embedding:
    """The three representations M3 produces for one text."""

    dense: np.ndarray    # shape (dim,): one normalized vector (the [CLS] embedding)
    sparse: dict         # {token_id: weight}: the importance of each token (lexical weights)
    colbert: np.ndarray  # shape (tokens, dim): one normalized vector per token (multi-vector)


class M3Embedder(TransformerEmbedder):
    """
    M3-Embedding (Chen et al., 2024), the model released as BAAI/bge-m3.

    One XLM-RoBERTa encoder (up to 8,192 tokens, 100+ languages, including Greek)
    gives THREE kinds of retrieval from a single forward pass (section 3.2):

    1. Dense:  the normalized hidden state of the first token, e = norm(H[0]).
               score = <e_q, e_p>
    2. Sparse (lexical): a weight per token, w_t = ReLU(W_lex . H[i]). A token that
               appears several times keeps its largest weight.
               score = sum over the tokens shared by query and passage of w_q * w_p
    3. Multi-vector (ColBERT): one normalized vector per token, E = norm(W_mul . H).
               score = mean over query tokens of (max over passage tokens of E_q[i] . E_p[j])

    The final score of the hybrid retrieval combines them (equation 1):
               s_rank = w1 * s_dense + w2 * s_lex + w3 * s_mul

    The two projection matrices W_lex and W_mul are stored in the checkpoint as
    `sparse_linear.pt` and `colbert_linear.pt`, next to the encoder, and are
    loaded automatically.

    Two ways to use it:
      - embed_documents() / embed_queries(): dense vectors only (the BaseEmbedder interface),
        so M3 can be swapped with SBERT or E5.
      - encode() + scores(): all three representations and the hybrid score.

    Cost: the multi-vector representation stores one vector per token, so it is
    much bigger than a dense vector. In the paper it is used to RE-RANK the
    candidates found with the dense (and sparse) methods, not to search everything.
    """

    label = "M3"
    default_model = "BAAI/bge-m3"
    default_pooling = "cls"
    default_max_length = 8192
    default_batch_size = 8  # the model is large (~570M parameters)

    # (w1, w2, w3) = (dense, sparse, multi-vector). The values the paper uses for
    # multilingual retrieval (MIRACL / MKQA). For long documents (MLDR) it uses (0.15, 0.5, 0.35).
    DEFAULT_WEIGHTS = (1.0, 0.3, 1.0)

    def __init__(self, model_name = None, **options):
        """
        Args:
            model_name: "BAAI/bge-m3" (default) or a local folder that contains the model
                        files plus `sparse_linear.pt` and `colbert_linear.pt`.
            **options:  The options of TransformerEmbedder (max_length, batch_size, device, use_fp16, ...).
        """
        super().__init__(model_name, **options)
        self.sparse_linear = self._load_head("sparse_linear.pt")    # hidden size -> 1 weight per token
        self.colbert_linear = self._load_head("colbert_linear.pt")  # hidden size -> multi-vector size
        # Special tokens (<s>, </s>, <pad>, ...) are not words: they get no sparse weight
        self._special_ids = set(self.tokenizer.all_special_ids)

    # ---- public API ------------------------------------------------------------
    def encode(self, texts):
        """
        Compute the dense, sparse and multi-vector representations of the texts.
        No prefix is used (M3 does not need one) and queries and documents are encoded alike.

        Args:
            texts: The texts to encode.

        Returns:
            One M3Embedding per text, in the same order.
        """
        if isinstance(texts, str):
            texts = [texts]
        return self._in_batches(texts, self._m3_batch)

    def scores(self, query, documents, weights = DEFAULT_WEIGHTS):
        """
        Score one query against several documents with the three methods and their combination.

        Args:
            query:     The encoded query.
            documents: The encoded documents.
            weights:   (w1, w2, w3) for the dense, sparse and multi-vector scores in the hybrid score.

        Returns:
            {"dense": ..., "sparse": ..., "colbert": ..., "hybrid": ...}; each value is an
            array with one score per document. Rank the documents by "hybrid" (higher = better).
        """
        dense = np.array([float(query.dense @ doc.dense) for doc in documents])
        sparse = np.array([
            sum(weight * doc.sparse[token] for token, weight in query.sparse.items() if token in doc.sparse)
            for doc in documents
        ])
        # similarity of every query token to every passage token, best match per query token, averaged
        colbert = np.array([float((query.colbert @ doc.colbert.T).max(axis=1).mean()) for doc in documents])

        w1, w2, w3 = weights
        return {
            "dense": dense,
            "sparse": sparse,
            "colbert": colbert,
            "hybrid": w1 * dense + w2 * sparse + w3 * colbert,
        }

    # ---- internals -------------------------------------------------------------
    def _load_head(self, filename):
        """Load a projection matrix (a Linear layer) stored next to the model."""
        if os.path.isdir(self.model_name):
            path = os.path.join(self.model_name, filename)
        else:
            path = hf_hub_download(repo_id=self.model_name, filename=filename)

        state = torch.load(path, map_location="cpu")
        out_features, in_features = state["weight"].shape  # the layer's size is read from the file
        head = torch.nn.Linear(in_features, out_features)
        head.load_state_dict(state)
        return head.to(self.device).eval()

    @torch.no_grad()
    def _m3_batch(self, texts):
        """The three representations of every text of a batch (one forward pass)."""
        hidden, encoded = self._run_model(texts)
        mask = encoded["attention_mask"]

        dense = self._pool(hidden, mask).cpu().numpy()                                   # (batch, dim)
        token_weights = torch.relu(self.sparse_linear(hidden)).squeeze(-1).cpu().numpy()  # (batch, tokens)
        # multi-vector: skip the first token ([CLS]), as in the reference implementation
        colbert = F.normalize(self.colbert_linear(hidden[:, 1:]), p=2, dim=-1).cpu().numpy()  # (batch, tokens-1, dim)
        token_ids = encoded["input_ids"].cpu().numpy()
        lengths = mask.sum(dim=1).tolist()  # real tokens per text (padding is on the right)

        return [
            M3Embedding(
                dense=dense[i],
                sparse=self._sparse_weights(token_ids[i][:n], token_weights[i][:n]),
                colbert=colbert[i, :n-1],
            )
            for i, n in enumerate(lengths)
        ]

    def _sparse_weights(self, token_ids, weights):
        """{token_id: weight} keeping only positive weights, no special tokens, and the max per token."""
        result = {}
        for token_id, weight in zip(token_ids.tolist(), weights.tolist()):
            if token_id in self._special_ids or weight <= 0:
                continue
            if weight > result.get(token_id, 0.0):
                result[token_id] = weight
        return result