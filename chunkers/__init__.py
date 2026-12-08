"""
Chunking strategies. Every strategy is a subclass of BaseChunker:

    chunker = create_chunker("recursive", max_words=80, overlap=15)
    chunks = chunker.chunk_documents(documents)   # documents come from the loaders

or, for a single text:

    chunks = chunker.chunk(text, source, metadata)

LLM-based strategies ("proposition", "raptor") take an `llm=LLMClient(...)` option.
"""
import inspect
from .base_chunker import BaseChunker, Chunk, tokenize
from .fixed import FixedChunker
from .proposition import PropositionChunker
from .recursive import RecursiveChunker, DEFAULT_SEPARATORS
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
        **options: Constructor arguments of that strategy (max_words, overlap, min_words, separators, llm, ...).
                   Anything left out uses sensible strategy defaults.

    Raises:
        ValueError: if the strategy name is unknown.

    Returns:
        Configured chunker instance.
    """
    try:
        chunker_class = CHUNKERS[strategy]
    except KeyError:
        raise ValueError(
            f"Unsupported chunking strategy: {strategy!r}. Choose one of {CHUNK_STRATEGIES}"
        ) from None

    defaults = {
        "max_words": 250,
        "overlap": 45,
        "min_words": 10,
        "separators": DEFAULT_SEPARATORS,
    }
    merged = {**defaults, **options}

    sig = inspect.signature(chunker_class.__init__)
    params = sig.parameters
    accepts_kwargs = any(
        p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
    )

    if accepts_kwargs:
        filtered = merged
    else:
        allowed_keys = {name for name in params if name != "self"}
        filtered = {k: v for k, v in merged.items() if k in allowed_keys}

    return chunker_class(**filtered)