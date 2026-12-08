from __future__ import annotations
from .base_chunker import BaseChunker, tokenize, Chunk
import re

class SemanticChunker(BaseChunker):
    """
    Groups consecutive sentences that talk about the same thing.

    Similarity between two neighbouring sentences is the Jaccard overlap of
    their word sets (shared words / all words). A new chunk starts when the
    similarity drops below `threshold`, or when the chunk would get too long.
    No model is needed.
    """
    strategy="semantic"

    # A sentence ends after . ! ? followed by whitespace; a blank line also ends one
    _SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n{2,}")

    def __init__(self, max_words, min_words, threshold=0.25):
        """
        Args:
            max_words: Maximum words per chunk.
            min_words: Chunks shorter than this are dropped.
            threshold: Minimum similarity (0 to 1) for a sentence to join the previous one. Higher = more, smaller chunks.
        """
        super().__init__(max_words, min_words)
        self.threshold = threshold

    def _chunk(self, text, source):
        """
        Split text into semantic chunks based on sentence similarity and max_words.

        Args:
            text: Source text to split into chunks.
            source: Document source identifier.

        Returns:
            List of Chunk instances created from grouped sentences.
        """
        sentences = [s.strip() for s in self._SENTENCE_RE.split(text.strip()) if s.strip()]
        if not sentences:
            return []

        groups = self._group_sentences(sentences)
        blocks = [" ".join(group).strip() for group in groups if " ".join(group).strip()]
        return self._make_chunks(source, blocks)

    def _group_sentences(self, sentences):
        """Walk through the sentences and start a new group wherever the topic changes."""
        groups = [[sentences[0]]]
        prev_tokens = set(tokenize(sentences[0]))
        for sentence in sentences[1:]:
            tokens = set(tokenize(sentence))
            similarity = self._jaccard(prev_tokens, tokens)
            group_words = sum(len(s.split()) for s in groups[-1])
            if similarity < self.threshold or group_words + len(sentence.split()) > self.max_words:
                groups.append([sentence]) #topic change or full group -> start a new group
            else:
                groups[-1].append(sentence) #same topic -> extend the current group
            prev_tokens = tokens
        return groups

    @staticmethod
    def _jaccard(a, b):
        """
        Shared words divided by all words (0.0 if both sets are empty).
        """
        union = a | b
        return len(a & b) / len(union) if union else 0.0

