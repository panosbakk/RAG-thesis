from __future__ import annotations
import re
from abc import ABC, abstractmethod
from typing import Any, Iterable

# A chunk is a plain dict with (at least) these keys:
#   "source"   (str)       : label of the document the text came from
#   "content"  (str)       : the chunk text
#   "tokens"   (list[str]) : lowercased words of the content (for keyword search)
#   "strategy" (str)       : name of the chunking strategy that made it
#   "metadata" (dict)      : the metadata of the document it came from (page number, url, ...)

Chunk = dict[str, Any]

# A word = a run of 2+ letters or digits in ANY language. Accents are kept
# (so Greek "δυσπροσαρμογής" is one token), and "_" is a separator.
_TOKEN_RE = re.compile(r"[^\W_]{2,}")

def tokenize(text):
    """
    Splits text into lowercase words (2+ letters or digits, any language)
    """
    return _TOKEN_RE.findall(text.lower())

class BaseChunker(ABC):
    """
    Contract that every chunking strategy must follow.

    A subclass must:
      - set `strategy` (the name stored in every chunk)
      - implement `_chunk()`

    Shared behaviour lives here, so the subclasses contain only their own algorithm:
      - `chunk()`            split one text (handles empty text, attaches the metadata)
      - `chunk_documents()`  split a whole list of loaded documents
      - `_make_chunk()`      builds one chunk dict
      - `_make_chunks()`     builds chunk dicts for many texts, dropping the too-short ones
    """
    strategy = ""
    def __init__(self, max_words, min_words):
        """
        Args:
            max_words: Target maximum number of words in a chunk.
            min_words: Chunks with fewer words than this are discarded.
        """
        self.max_words = max_words
        self.min_words = min_words

    def chunk(self, text, source, metadata=None):
        """
        Split a text into chunks.

        Args:
            text:     The text to split (e.g. the "content" of a loaded document).
            source:   Label stored in every chunk (e.g. the document's "source").
            metadata: Information about the document (page number, url, collection, ...).
                      Every chunk gets its own copy in its "metadata" key.

        Returns:
            A list of chunk dicts ([] if the text is empty).
        """
        chunks = self._chunk(text, source) if text.strip() else []
        for chunk in chunks:
            chunk["metadata"] = dict(metadata or {}) # a copy per chunk, so they never share one dict
        return chunks

    def chunk_documents(self, documents):
        """
        Split a list of documents produced by the loaders.

        Args:
            documents: Dicts with "content", "source" and (optionally) "metadata".

        Returns:
            One flat list with the chunks of all documents. Each chunk keeps the
            source and metadata of the document it came from.
        """
        chunks = []
        for doc in documents:
            chunks.extend(self.chunk(doc["content"], doc["source"], doc.get("metadata")))
        return chunks
    
    @abstractmethod
    def _chunk(self, text, source):
         """The strategy-specific algorithm. `text` is never empty here."""

    # ---- helpers shared by all strategies ----
    def _make_chunk(self, source, text, extra=None):
        """Build one chunk dict. `extra` adds strategy-specific keys."""
        cleaned = text.strip()
        chunk = {
            "source": source,
            "content": cleaned,
            "tokens": tokenize(cleaned),
            "strategy": self.strategy
        }
        if extra:
            chunk.update(extra)
        return chunk

    def _make_chunks(self, source, texts):
        """Build chunk dicts for every text that has at least `min_words` words."""
        return [
            self._make_chunk(source, text) for text in texts if len(text.split()) >= self.min_words
        ]