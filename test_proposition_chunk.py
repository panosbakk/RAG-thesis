"""
Load ONE PDF from DATA, chunk it with the proposition strategy, print every chunk.

Ollama must be running. Run from the project root:
    python3 run_proposition_pdf.py D2.3                       # part of the PDF's file name
    python3 run_proposition_pdf.py D2.3 --first-words 600     # only the start of the PDF (quick test)
    python3 run_proposition_pdf.py D2.3 --model llama3.2:3b --base-url http://my-server:11434
    python3 run_proposition_pdf.py D2.3 --no-cache            # ignore saved LLM answers
"""

from __future__ import annotations  # lets `X | None` work on Python < 3.10

import argparse
import logging
import re
import time
from pathlib import Path

from chunkers import RecursiveChunker, PropositionChunker
from llm_client import DEFAULT_BASE_URL, DEFAULT_MODEL, LLMClient
from loaders import PDFLoader

DATA_DIR = Path(__file__).parent / "DATA"

# Boundaries to try, from the largest to the smallest
DEFAULT_SEPARATORS = ("\n\n", "\n", ". ", " ")

class ProgressLLM(LLMClient):
    """An LLMClient that prints its progress and counts failed calls."""

    total = 0     # number of calls we expect (one per passage)
    calls = 0
    failures = 0

    def generate(self, prompt, system, temperature=0.1, num_predict=512):
        self.calls += 1
        print(f"  [{self.calls}/{self.total}] asking the model ({len(prompt.split())} words)...", flush=True)
        try:
            return super().generate(prompt, system, temperature, num_predict)
        except Exception:
            self.failures += 1
            raise  # the chunker handles it (sentence-split fallback)


def resolve_pdf(query):
    """Find the PDF: direct path first, otherwise search inside DATA."""
    direct = Path(query)
    if direct.is_file():
        return direct

    matches = [p for p in DATA_DIR.rglob("*.pdf") if query.lower() in p.name.lower()]
    if not matches:
        print(f"No .pdf file found for '{query}' (looked in {DATA_DIR}).")
        return None
    if len(matches) > 1:
        print(f"'{query}' matches {len(matches)} files, be more specific:")
        for m in matches[:20]:
            print("   ", m.relative_to(DATA_DIR).as_posix())
        return None
    return matches[0]


def first_words(text, n):
    """Return the beginning of the text up to its n-th word (line breaks are kept)."""
    for count, match in enumerate(re.finditer(r"\S+", text), start=1):
        if count == n:
            return text[: match.end()]
    return text


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file", help="PDF path, or part of a PDF name inside DATA")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Ollama model (default {DEFAULT_MODEL})")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help=f"Ollama address (default {DEFAULT_BASE_URL})")
    parser.add_argument("--max-words", type=int, default=500, help="words per passage sent to the LLM (default 500)")
    parser.add_argument("--min-words", type=int, default=4, help="drop propositions shorter than this (default 4)")
    parser.add_argument("--first-words", type=int, help="only use the first N words of the PDF")
    parser.add_argument("--no-cache", action="store_true", help="ignore and do not save cached LLM answers")
    args = parser.parse_args()

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")  # shows LLM fallback warnings

    path = resolve_pdf(args.file)
    if path is None:
        return

    # 1. Load the PDF ------------------------------------------------------
    source = path.relative_to(DATA_DIR).as_posix() if DATA_DIR in path.parents else path.name
    documents = PDFLoader().load(str(path), source)
    print(f"PDF      : {source}")
    if not documents:
        print("No text could be extracted (scanned PDF? it would need OCR).")
        return
    if args.first_words:
        for doc in documents:
            doc["content"] = first_words(doc["content"], args.first_words)
    text = documents[0]["content"]
    print(f"Loaded   : {len(text):,} characters, {len(text.split()):,} words")
    print(f"Metadata : {documents[0]['metadata']}")

    # 2. Check the LLM server -------------------------------------------------
    llm = ProgressLLM(model=args.model, base_url=args.base_url, cache_dir=None if args.no_cache else ".chunk_cache")
    if not llm.is_available():
        print(f"\nCannot reach Ollama at {args.base_url}. Start it (or pass --base-url) and try again.")
        return

    # 3. Chunk with the proposition strategy ----------------------------------------
    # One LLM call is made per passage; count them first so the progress makes sense
    llm.total = len(RecursiveChunker(max_words=args.max_words, overlap=0, min_words=1, separators=DEFAULT_SEPARATORS).chunk(text, source))
    print(f"Model    : {args.model} at {args.base_url}")
    print(f"Passages : {llm.total} (one LLM call each)\n")

    chunker = PropositionChunker(max_words=args.max_words, min_words=args.min_words, llm=llm)
    started = time.time()
    chunks = chunker.chunk_documents(documents)
    elapsed = time.time() - started

    # 4. Print every chunk ------------------------------------------------------------------
    print("\n" + "=" * 70)
    print(f"{len(chunks)} PROPOSITION CHUNKS")
    print("=" * 70)
    for number, chunk in enumerate(chunks, start=1):
        print(f"[{number:03d}] ({len(chunk['content'].split())} words)")
        print(chunk["content"])
        print()

    # 5. Summary ----------------------------------------------------------------------------------------
    print("=" * 70)
    avg_words = sum(len(c["content"].split()) for c in chunks) / len(chunks) if chunks else 0
    print(f"Chunks: {len(chunks)} | average {avg_words:.1f} words | took {elapsed:.1f} s")
    if llm.failures:
        print(f"WARNING: {llm.failures} LLM call(s) failed; those passages were split into sentences instead.")


if __name__ == "__main__":
    main()