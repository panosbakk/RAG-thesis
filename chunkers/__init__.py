"""
Chunking strategies. Every strategy is a subclass of BaseChunker:

    chunker = create_chunker("recursive", max_words=80, overlap=15)
    chunks = chunker.chunk_documents(documents)   # documents come from the loaders

or, for a single text:

    chunks = chunker.chunk(text, source, metadata)

LLM-based strategies ("proposition", "raptor") take an `llm=LLMClient(...)` option.
"""

from .base_chunker import BaseChunker, Chunk, tokenize
from .fixed import FixedChunker
from .proposition import PropositionChunker
from .recursive import RecursiveChunker
from .semantic import SemanticChunker

# Strategy name -> class. To add a strategy: write the subclass and register it here.
CHUNKERS = {
    "fixed": FixedChunker,
    "recursive": RecursiveChunker,
    "semantic": SemanticChunker,
    "proposition": PropositionChunker,
}

CHUNK_STRATEGIES = list(CHUNKERS)


def create_chunker(strategy, **options):
    """
    Build the chunker for a strategy name.

    Args:
        strategy: One of CHUNK_STRATEGIES.
        **options: Constructor arguments of that strategy (max_words, overlap, llm, ...).
                   Anything left out uses the strategy's own default.

    Raises:
        ValueError: if the strategy name is unknown.
    """
    try:
        chunker_class = CHUNKERS[strategy]
    except KeyError:
        raise ValueError(
            f"Unsupported chunking strategy: {strategy!r}. Choose one of {CHUNK_STRATEGIES}"
        ) from None
    return chunker_class(**options)