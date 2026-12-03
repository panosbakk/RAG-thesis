from __future__ import annotations
from .base_chunker import BaseChunker
from .fixed import FixedChunker

# Boundaries to try, from the largest to the smallest
DEFAULT_SEPARATORS = ("\n\n", "\n", ". ", " ")

class RecursiveChunker(BaseChunker):
    """
    Splits the text on the biggest natural boundary first (paragraphs), and only
    if a piece is still too long goes down to the next one (lines, then
    sentences, then single words). Small neighbouring pieces are merged back
    together up to `max_words`.

    Chunks therefore tend to follow the structure of the text.
    """
    strategy = "recursive"
    

    def __init__(self, max_words, overlap, min_words, separators):
        """
        Args:
            max_words:  Maximum words per chunk.
            overlap:    Words copied from the end of the previous chunk to the start of the next.
            min_words:  Chunks shorter than this are dropped.
            separators: Boundaries to split on, largest first. Default: paragraph, line, sentence, space.
        """
        super().__init__(max_words, min_words)
        self.overlap = overlap
        self.separators = list(separators or self.DEFAULT_SEPARATORS)
        # Fallback for pieces with no separator left: cut them into fixed windows
        self._fixed = FixedChunker(max_words=max_words, overlap=overlap, min_words=1)

    def _chunk(self, text, source):
        blocks = self._split(text, 0)
        return self._make_chunks(source, self._add_overlap(blocks))

    def _split(self, segment, sep_index):
        """
        Split a segment into blocks of at most `max_words` words.

        Args:
            segment: Text to split.
            sep_idx: Index in `self.separators` of the boundary to try now.

        Returns:
            A list of text blocks.
        """
        cleaned = segment.strip()
        if not cleaned:
            return []

        #small enough, or no boundary left to try -> stop splitting
        if len(cleaned.split()) <= self.max_words or sep_index >= len(self.separators):
            return self._fixed.split(cleaned)

        sep = self.separators[sep_index]
        merged = []
        current = "" #the block being built by merging smaller parts

        for part in cleaned.split(sep):
            candidate = f"{current}{sep}{part}" if current else part
            if len(candidate.split()) <= self.max_words:
                current = candidate #still fits -> keep merging
            else:
                if current.strip():
                    merged.append(current.strip())
                merged.extend(self._split(part, sep_index+1)) # too big -> use a smaller boundary
                current = ""
        if current.strip():
            merged.append(current.strip())
        return merged

    def _add_overlap(self, blocks):
        """
        Prefix every block (except the first)
        with the last `overlap` words of the previous block.
        """
        if self.overlap <= 0:
            return blocks
        overlapped = []
        for idx, block in enumerate(blocks):
            if idx > 0:
                tail = " ".join(blocks[idx - 1].split()[-self.overlap:])
                block = f"{tail}{block}".strip()
            overlapped.append(block)
        return overlapped

