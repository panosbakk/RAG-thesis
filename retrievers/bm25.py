import numpy as np
from .base_retriever import BaseRetriever
import re
from rank_bm25 import BM25Okapi

class BM25Retriever(BaseRetriever):
    """
    BM25 retriever that uses the BM25 algorithm to retrieve relevant documents based on a query.
    """
    def __init__(self, k1=1.5, b=0.75, pooling="max"):
        """
        Initialize the BM25 retriever with the given parameters.

        Args:
            k1: Term frequency saturation parameter.
            b: Length normalization parameter.
            pooling: Pooling method to use for combining scores from multiple chunks. Must be one of 'max', 'mean', or 'sum'.
        """
        if pooling not in ["max", "mean", "sum"]:
            raise ValueError("Pooling must be one of 'max', 'mean', or 'sum'.")
        
        self.k1 = k1
        self.b = b
        self.pooling = pooling
        self.chunks = []
        self.tokenized_chunks = []
        self.bm25 = None

    def _tokenize(self, text):
        """
        Tokenize the input text into a list of lowercase words.

        Args:
            text: The text to tokenize.

        Returns:
            A list of lowercase words.
        """
        return re.findall(r"\w+", text.lower())

    def _extract_tokens(self, chunk):
        """
        Get tokens from a chunk dict if already present, otherwise tokenize content.

        Args:
            chunk: Chunk dictionary containing text or precomputed tokens.

        Returns:
            A list of lowercase tokens.
        """
        if isinstance(chunk, dict):
            if chunk.get("tokens"):
                return [token.lower() for token in chunk["tokens"]]
            return self._tokenize(chunk.get("content", ""))
        return self._tokenize(str(chunk))

    def _term_scores(self, term, doc_len):
        """
        Compute per-document BM25 scores for a single query term.

        Args:
            term: Query token string.
            doc_len: Array of document lengths.

        Returns:
            A 1D numpy array of scores for each indexed chunk.
        """
        num_docs = self.bm25.corpus_size
        freqs = np.array([doc.count(term) for doc in self.tokenized_chunks], dtype=float)
        df = np.count_nonzero(freqs)

        if df == 0:
            return np.zeros(num_docs, dtype=float)

        idf = np.log((num_docs - df + 0.5) / (df + 0.5) + 1.0)
        norm_len = 1.0 - self.b + self.b * (doc_len / self.bm25.avgdl)
        tf_component = (freqs * (self.k1 + 1.0)) / (freqs + self.k1 * norm_len)
        return idf * tf_component

    def _pool(self, term_score_matrix):
        """
        Pool term-level scores into a single score per chunk.

        Args:
            term_score_matrix: 2D array of shape (num_query_terms, num_chunks).

        Returns:
            A 1D numpy array of pooled scores per chunk.
        """
        if term_score_matrix.size == 0:
            return np.zeros(len(self.chunks), dtype=float)
        if self.pooling == "max":
            return np.max(term_score_matrix, axis=0)
        if self.pooling == "mean":
            return np.mean(term_score_matrix, axis=0)
        return np.sum(term_score_matrix, axis=0)

    def index(self, chunks):
        """
        Index the chunks of your documents.

        Args:
            chunks: The chunks to index.
        """
        self.chunks = list(chunks)
        self.tokenized_chunks = [self._extract_tokens(chunk) for chunk in self.chunks]
        self.bm25 = BM25Okapi(self.tokenized_chunks, k1=self.k1, b=self.b)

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

        query_tokens = self._tokenize(query)
        if not query_tokens:
            return self.chunks[:top_k]

        doc_len = np.array(self.bm25.doc_len, dtype=float)
        per_term = np.vstack([self._term_scores(token, doc_len) for token in query_tokens])
        scores = self._pool(per_term)

        top_indices = np.argsort(-scores)[:top_k]
        return [self.chunks[i] for i in top_indices]