from abc import ABC, abstractmethod


class BaseEmbedder(ABC):
    """
    Contract that every embedding model must follow.

    An embedder turns texts into vectors, so that texts with a similar meaning
    get vectors that are close together. For retrieval (RAG) the two sides are
    embedded separately:
      - the chunks of your documents  -> embed_documents()
      - the user's question           -> embed_queries()
    Some models (E5) treat the two sides differently, others (SBERT) do not, so
    always call the method that matches the side.

    Both methods return L2-normalized vectors by default, so the dot product of
    two vectors is their cosine similarity:  scores = query_vectors @ document_vectors.T

    A subclass must implement `embed_documents()` and `embed_queries()`.
    """
    # Short name used in logs and messages e.g. "E5" or "SBERT"
    label = ""

    @abstractmethod
    def embed_documents(self, texts):
        """
        Embed the texts that will be searched (e.g. the content of your chunks).

        Args:
            texts: The texts to embed.

        Returns:
            A float32 array of shape (len(texts), dimension), one row per text, in the same order.
        """

    @abstractmethod
    def embed_queries(self, texts):
        """
        Embed the questions that will be used to search.

        Args:
            texts: The queries to embed.

        Returns:
            A float32 array of shape (len(texts), dimension), one row per text, in the same order.
        """