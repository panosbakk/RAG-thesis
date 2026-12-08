from abc import ABC, abstractmethod

class BaseRetriever(ABC):
    """
    Contract that every retriever must follow.

    A retriever takes a query and returns a list of relevant documents.
    """

    @abstractmethod
    def index(self, chunks):
        """
        Index the chunks of your documents.

        Args:
            chunks: The chunks to index.
        """

    @abstractmethod
    def retrieve(self, query, top_k=5):
        """
        Retrieve the most relevant documents for a given query.

        Args:
            query: The query to search for.
            top_k: The number of documents to return.

        Returns:
            A list of the most relevant documents, in order of relevance.
        """