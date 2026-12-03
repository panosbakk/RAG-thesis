from __future__ import annotations
from .base_chunker import BaseChunker

class FixedChunker(BaseChunker):
    """
    Cuts the text into windows of `max_words` words, sliding forward by
    (max_words - overlap) words each time, so neighbouring chunks share
    `overlap` words.

    Simple and fast, but it ignores sentence and paragraph boundaries.
    """
    strategy = "fixed"

    def __init__(self, max_words, overlap, min_words):
        """
        Args:
            max_words: Words per window.
            overlap:   Words shared by two consecutive windows.
            min_words: Windows shorter than this (usually the last one) are dropped.
        """
        super().__init__(max_words, min_words)
        self.overlap = overlap

    def _chunk(self, text, source):
        return self._make_chunks(source, self.split(text))

    def split(self, text):
        """
        Cut a text into overlapping windows of words.

        Public because RecursiveChunker reuses it for pieces that cannot be
        split any further.

        Returns:
            The window texts (no minimum-length filtering).
        """
        words = text.split()
        step = max(1, self.max_words - self.overlap) #how far the window moves each time
        windows = []
        for start in range(0, len(words), step):
            windows.append(" ".join(words[start:start + self.max_words]))
            if start + self.max_words >= len(words): #this window has reached the maximum capacity
                break
        return windows
    
