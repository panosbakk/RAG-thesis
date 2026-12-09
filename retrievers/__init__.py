import numpy as np

from .base_retriever import BaseRetriever
from .bm25 import BM25Retriever
from .colbert import ColBERTRetriever
from .dpr import DPRRetriever
from .hybrid import HybridBM25DPRRetriever

RETRIEVERS = {
    "bm25": BM25Retriever,
    "dpr": DPRRetriever,
    "colbert": ColBERTRetriever,
    "hybrid": HybridBM25DPRRetriever,
}

RETRIEVER_OPTIONS = list(RETRIEVERS)


def _default_token_adapter(embedder):
    """
    Build a fallback token-matrix encoder from a dense embedder when no
    native multi-vector token encoder is provided.

    Args:
        embedder: Pre-built embedder instance.

    Returns:
        Callable mapping a list of texts to a list of 2D float32 arrays.
    """
    def _encode_tokens(texts):
        if hasattr(embedder, "embed_documents"):
            dense = np.asarray(embedder.embed_documents(texts), dtype=np.float32)
        else:
            dense = np.asarray(embedder.encode(texts), dtype=np.float32)
        if dense.ndim == 1:
            dense = dense[None, :]
        return [dense[i : i + 1, :] for i in range(dense.shape[0])]

    return _encode_tokens


def create_retriever(retriever_name, embedder=None, **options):
    """
    Instantiate a retriever by name with sensible defaults and embedder wiring.

    Args:
        retriever_name: One of RETRIEVER_OPTIONS ('bm25', 'dpr', 'colbert', 'hybrid').
        embedder: Optional pre-built embedder instance for dense/hybrid/colbert retrievers.
        **options: Additional keyword arguments for the target retriever or fusion setup.

    Raises:
        ValueError: If retriever_name is not supported.

    Returns:
        Configured (unindexed) retriever instance implementing BaseRetriever.
    """
    if retriever_name not in RETRIEVERS:
        raise ValueError(
            f"Unsupported retriever: {retriever_name!r}. Choose one of {RETRIEVER_OPTIONS}"
        )

    if retriever_name == "bm25":
        bm25_opts = {"k1": 1.5, "b": 0.75, "pooling": "max"}
        bm25_opts.update(options)
        return BM25Retriever(**bm25_opts)

    if retriever_name == "dpr":
        dpr_opts = {"normalize": True, "embedder": embedder}
        dpr_opts.update(options)
        return DPRRetriever(**dpr_opts)

    if retriever_name == "colbert":
        colbert_opts = {
            "query_maxlen": 32,
        }
        if isinstance(embedder, str):
            colbert_opts["model_name"] = embedder
        colbert_opts.update(options)
        if "query_max_tokens" in colbert_opts and "query_maxlen" not in options:
            colbert_opts["query_maxlen"] = colbert_opts.pop("query_max_tokens")
        else:
            colbert_opts.pop("query_max_tokens", None)

        allowed_keys = {
            "model_name",
            "dim",
            "query_maxlen",
            "doc_maxlen",
            "mask_punctuation",
            "device",
        }
        filtered_opts = {k: v for k, v in colbert_opts.items() if k in allowed_keys}
        return ColBERTRetriever(**filtered_opts)

    if retriever_name == "hybrid":
        bm25 = BM25Retriever(
            k1=options.get("k1", 1.5),
            b=options.get("b", 0.75),
            pooling=options.get("pooling", "max"),
        )
        dpr = DPRRetriever(
            embedder=embedder,
            normalize=options.get("normalize", True),
        )
        hybrid_opts = {
            "fusion_method": options.get("fusion_method", "normalized_linear"),
            "alpha": options.get("alpha", 0.5),
        }
        for key in ("bm25_weight", "rrf_k", "candidate_multiplier"):
            if key in options:
                hybrid_opts[key] = options[key]
        return HybridBM25DPRRetriever(
            bm25_retriever=bm25,
            dpr_retriever=dpr,
            **hybrid_opts,
        )

    raise ValueError(f"Unsupported retriever: {retriever_name!r}")