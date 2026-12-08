from __future__ import annotations
import logging
import re

from llm_client import LLMClient, LLMError

from .base_chunker import BaseChunker
from .recursive import RecursiveChunker
DEFAULT_SEPARATORS = ("\n\n", "\n", ". ", " ")
logger = logging.getLogger(__name__)

class PropositionChunker(BaseChunker):
    """
    Proposition chunking (from the "Dense X Retrieval" paper).

    The text is first cut into passages, then an LLM rewrites every passage as a
    list of short, self-contained factual statements ("propositions"), with
    pronouns replaced by what they refer to. Each proposition becomes a chunk.

    If the LLM cannot be reached, the passage is split into sentences instead
    (a warning is logged), so a run does not crash.
    """
    strategy="proposition"
    SYSTEM_PROMPT = (
        "Decompose the text into short, atomic, self-contained factual propositions. "
        "Resolve pronouns and ambiguous references using the passage context. "
        "Output ONLY one proposition per line, with no bullets, numbers, or commentary."
    )

    # A list marker the model may put at the start of a line: a bullet ("-", "*", "•")
    # or a number with punctuation ("1.", "2)", "(3)"), followed by a space.
    # A plain number is real text and is kept: "100 firms joined", "3.5 million people".
    _LIST_MARKER_RE = re.compile(r"^\s*(?:(?:[-*•]+|\(?\d+[.)])\s+)+")
    _SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")

    def __init__(self, max_words, min_words, llm=None):
        """
        Args:
            max_words: Maximum words of a passage sent to the LLM in one request.
            min_words: Propositions shorter than this are dropped.
            llm:       Client used to call the model (a default LLMClient if None).
        """
        super().__init__(max_words, min_words)
        self.llm = llm or LLMClient()
        # Cuts the text into passages (no overlap, so no fact is sent twice)
        self._passage_splitter = RecursiveChunker(max_words=max_words, overlap=0, min_words=1, separators=DEFAULT_SEPARATORS)

    def _chunk(self, text, source):
        propositions = []
        for passage in self._passage_splitter.chunk(text, source):
            propositions.extend(self._extract_propositions(passage["content"]))
        return self._make_chunks(source, propositions)

    def _extract_propositions(self, passage):
        """
        Ask the LLM for the propositions of one passage (sentence split if the LLM fails).
        """
        try:
            answer = self.llm.generate(passage, system=self.SYSTEM_PROMPT, temperature=0.0)
        except LLMError as e:
            logger.warning("LLM failed, falling back to sentence split: %s", e)
            return [s.strip() for s in self._SENTENCE_RE.split(passage) if s.strip()]
        return [
            self._LIST_MARKER_RE.sub("", line).strip() for line in answer.splitlines() if line.strip()
        ]