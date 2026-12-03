"""
Embedding models. Every model is a subclass of BaseEmbedder:

    embedder = create_embedder("e5")                  # or "sbert", "m3"
    doc_vectors = embedder.embed_documents([chunk["content"] for chunk in chunks])
    query_vectors = embedder.embed_queries(["How is adaptation financed?"])
    scores = query_vectors @ doc_vectors.T            # cosine similarity (vectors are normalized)

M3 also offers sparse and multi-vector retrieval: see M3Embedder.encode() and M3Embedder.scores().
"""

from .base_embedder import BaseEmbedder
from .e5 import E5Embedder
from .m3 import M3Embedder, M3Embedding
from .sbert import SBERTEmbedder
from .transformer_embedder import TransformerEmbedder

# Embedder name -> class. To add a model: write the subclass and register it here.
EMBEDDERS = {
    "sbert": SBERTEmbedder,
    "e5": E5Embedder,
    "m3": M3Embedder,
}

EMBEDDER_NAMES = list(EMBEDDERS)


def create_embedder(name, **options):
    """
    Build the embedder for a name.

    Args:
        name:     One of EMBEDDER_NAMES.
        **options: Constructor arguments (model_name, pooling, max_length, batch_size, device, ...).
                   Anything left out uses the model's own default.

    Raises:
        ValueError: if the name is unknown.
    """
    try:
        embedder_class = EMBEDDERS[name]
    except KeyError:
        raise ValueError(f"Unknown embedder: {name!r}. Choose one of {EMBEDDER_NAMES}") from None
    return embedder_class(**options)