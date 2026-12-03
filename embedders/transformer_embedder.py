from typing import Any

import numpy as np
import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer

from .base_embedder import BaseEmbedder


# --------------------------------------------------------------------------- #
# Pooling: turn the vectors of all tokens of a text into ONE vector.
# `hidden` has shape (batch, tokens, dim); `mask` has shape (batch, tokens) and is
# 1 for real tokens and 0 for padding. These are the three strategies of the
# SBERT paper (section 3).
# --------------------------------------------------------------------------- #
def mean_pooling(hidden, mask):
    """Average of the vectors of the real tokens (padding is ignored)."""
    weights = mask.unsqueeze(-1).to(hidden.dtype)  # (batch, tokens, 1)
    return (hidden * weights).sum(dim=1) / weights.sum(dim=1).clamp(min=1e-9)


def cls_pooling(hidden, mask):
    """The vector of the first token ([CLS] / <s>)."""
    return hidden[:, 0]


def max_pooling(hidden, mask):
    """For every dimension, the largest value over the real tokens (max-over-time)."""
    is_padding = mask.unsqueeze(-1) == 0
    return hidden.masked_fill(is_padding, torch.finfo(hidden.dtype).min).max(dim=1).values


POOLING = {"mean": mean_pooling, "cls": cls_pooling, "max": max_pooling}


def _auto_device():
    """Best available device: NVIDIA GPU, then Apple GPU (MPS), then CPU."""
    if torch.cuda.is_available():
        return torch.device("cuda")
    mps = getattr(torch.backends, "mps", None)
    if mps is not None and mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")

class TransformerEmbedder(BaseEmbedder):
    """
    The engine shared by SBERT, E5 and M3: a pre-trained transformer encoder
    (BERT / XLM-RoBERTa) + a pooling step + optional L2 normalization.

        text -> tokenizer -> transformer -> pooling -> normalize -> vector

    The models differ only in a few settings, which the subclasses set as class
    attributes: the default checkpoint, the pooling, the maximum length, and the
    prefixes that must be put in front of the text.

    Texts are processed in batches of similar length ("smart batching", SBERT
    paper section 7), so little time is wasted on padding, and the results are
    returned in the original order.
    """

    # ---- settings the subclasses override --------------------------------------
    default_model = ""         # Hugging Face name (or local folder) of the checkpoint
    default_pooling = "mean"   # "mean", "cls" or "max"
    default_max_length = 512   # texts longer than this many TOKENS are truncated
    default_batch_size = 32
    query_prefix = ""          # text added in front of every query
    document_prefix = ""       # text added in front of every document

    def __init__(
        self,
        model_name = None,
        pooling = None,
        max_length = None,
        batch_size = None,
        device = None,
        use_fp16 = False,
        normalize = True,
    ):
        """
        Args:
            model_name: Hugging Face model name or path of a local folder.
                        Default: the subclass's `default_model`.
            pooling:    "mean", "cls" or "max". Default: the subclass's `default_pooling`.
                        Use the pooling the checkpoint was trained with.
            max_length: Maximum number of tokens per text; longer texts are cut.
            batch_size: How many texts go through the model at once.
            device:     "cuda", "mps" or "cpu". Default: the best one available.
            use_fp16:   Use half precision (faster, less memory). Applied only on a GPU device.
            normalize:  L2-normalize the vectors, so that dot product = cosine similarity.
        """
        self.model_name = model_name or self.default_model
        self.pooling = pooling or self.default_pooling
        if self.pooling not in POOLING:
            raise ValueError(f"Unknown pooling {self.pooling!r}. Choose one of {list(POOLING)}")
        self.max_length = max_length or self.default_max_length
        self.batch_size = batch_size or self.default_batch_size
        self.normalize = normalize
        self.device = torch.device(device) if device else _auto_device()

        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self.model = AutoModel.from_pretrained(self.model_name).to(self.device).eval()
        if use_fp16 and self.device.type != "cpu":
            self.model.half()

    # ---- public API ------------------------------------------------------------
    def embed_documents(self, texts):
        return self._embed(texts, self.document_prefix)

    def embed_queries(self, texts):
        return self._embed(texts, self.query_prefix)

    # ---- internals -------------------------------------------------------------
    def _embed(self, texts, prefix):
        """Add the prefix, embed in batches, and stack the rows into one array."""
        if isinstance(texts, str):  # a single string by mistake: treat it as one text
            texts = [texts]
        rows = self._in_batches([prefix + text for text in texts], self._dense_batch)
        if not rows:
            return np.empty((0, self.model.config.hidden_size), dtype=np.float32)
        return np.stack(rows)

    def _in_batches(self, texts, encode_batch):
        """
        Apply `encode_batch` to the texts in batches of similar length.

        Args:
            texts:        The texts to process.
            encode_batch: Function taking a list of texts and returning one result per text.

        Returns:
            One result per text, in the ORIGINAL order of `texts`.
        """
        # Longest texts first: similar lengths end up in the same batch (little padding)
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]), reverse=True)
        results = [None] * len(texts)

        for start in range(0, len(order), self.batch_size):
            indices = order[start:start + self.batch_size]
            for index, result in zip(indices, encode_batch([texts[i] for i in indices])):
                results[index] = result
        return results

    def _run_model(self, texts):
        """
        Tokenize a batch and run the transformer.

        Returns:
            (hidden, encoded): `hidden` is the vector of every token, shape (batch, tokens, dim),
            and `encoded` holds the tokenizer output ("input_ids", "attention_mask").
        """
        encoded = self.tokenizer(
            texts,
            padding=True,            # pad to the longest text of this batch
            truncation=True,
            max_length=self.max_length,
            return_tensors="pt",
        ).to(self.device)
        hidden = self.model(**encoded).last_hidden_state.float()
        return hidden, encoded

    def _pool(self, hidden, mask):
        """Pooling (+ normalization): token vectors -> one vector per text, shape (batch, dim)."""
        pooled = POOLING[self.pooling](hidden, mask)
        return F.normalize(pooled, p=2, dim=-1) if self.normalize else pooled

    @torch.no_grad()
    def _dense_batch(self, texts):
        """One dense vector per text of the batch."""
        hidden, encoded = self._run_model(texts)
        return list(self._pool(hidden, encoded["attention_mask"]).cpu().numpy())