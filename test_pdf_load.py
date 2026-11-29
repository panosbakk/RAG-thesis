"""
Debug a single PDF: shows the raw pdfium text vs what PDFLoader returns.

Run from the project root:
    python3 test_pdf_load.py D5.1                 # part of a file name (searched in DATA)
    python3 test_pdf_load.py path/to/file.pdf     # or a direct path
    python3 test_pdf_load.py D5.1 --per-page      # one document per page
    python3 test_pdf_load.py D5.1 --page 3        # show the cleaned text of page 3
    python3 test_pdf_load.py D5.1 --chars 2000    # longer preview
"""

from __future__ import annotations  # lets `X | None` work on Python < 3.10

import argparse
import re
from collections import Counter
from pathlib import Path

import pypdfium2 as pdfium

from loaders import PDFLoader

DATA_DIR = Path(__file__).parent / "DATA"


def resolve_file(query: str) -> Path | None:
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


def section(title: str) -> None:
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def raw_first_page(path: Path) -> tuple[int, str]:
    """Return (page_count, raw text of page 1) straight from pdfium, no cleaning."""
    pdf = pdfium.PdfDocument(str(path))
    try:
        page_count = len(pdf)
        page = pdf[0]
        textpage = page.get_textpage()
        raw = textpage.get_text_range()
        textpage.close()
        page.close()
        return page_count, raw
    finally:
        pdf.close()


def repeated_lines(pages: list[str], min_share: float = 0.3) -> list[tuple[str, int]]:
    """Lines that appear on many pages (likely headers/footers)."""
    counter: Counter = Counter()
    for text in pages:
        for line in {l.strip() for l in text.splitlines() if len(l.strip()) > 10}:
            counter[line] += 1
    threshold = max(3, int(len(pages) * min_share))
    return [(l, n) for l, n in counter.most_common(5) if n >= threshold]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("file", help="file path, or part of a PDF name inside DATA")
    parser.add_argument("--per-page", action="store_true", help="one document per page")
    parser.add_argument("--page", type=int, help="show the cleaned text of this page (1-based)")
    parser.add_argument("--chars", type=int, default=800, help="preview length (default 800)")
    args = parser.parse_args()

    path = resolve_file(args.file)
    if path is None:
        return

    # 1. File -------------------------------------------------------------
    page_count, raw = raw_first_page(path)
    section(f"1. FILE: {path}")
    print(f"Size : {path.stat().st_size / 1024:.0f} KB")
    print(f"Pages: {page_count}")

    # 2. Raw text from pdfium ----------------------------------------------
    section("2. RAW TEXT of page 1 (pdfium, repr shows hidden characters)")
    print(repr(raw[:400]))
    print(f"\\r count on page 1: {raw.count(chr(13))}")

    # 3. Loader output -----------------------------------------------------
    loader = PDFLoader(per_page=args.per_page)
    docs = loader.load(str(path), path.name)
    section(f"3. LOADER OUTPUT (per_page={args.per_page})")
    print(f"Documents returned: {len(docs)}")
    if not docs:
        print("No text extracted (scanned PDF? it would need OCR).")
        return
    print(f"Total chars       : {sum(len(d['content']) for d in docs)}")
    print(f"First metadata    : {docs[0]['metadata']}")
    print(f"\n--- first {args.chars} chars ---")
    print(docs[0]["content"][:args.chars])
    print(f"\n--- last 300 chars of the last document ---")
    print(docs[-1]["content"][-300:])

    # 4. A specific page ---------------------------------------------------
    if args.page:
        section(f"4. PAGE {args.page}")
        page_docs = PDFLoader(per_page=True).load(str(path), path.name)
        match = [d for d in page_docs if d["metadata"].get("page") == args.page]
        if match:
            print(match[0]["content"])
        else:
            print("Page not found, or it has no text.")

    # 5. Repeated lines (headers / footers) ---------------------------------
    section("5. REPEATED LINES (possible headers/footers)")
    page_docs = PDFLoader(per_page=True).load(str(path), path.name)
    repeats = repeated_lines([d["content"] for d in page_docs])
    if repeats:
        for line, count in repeats:
            print(f"  {count:>4} pages: {line[:90]!r}")
    else:
        print("  None found.")

    # 6. Checks -------------------------------------------------------------
    section("6. CHECKS")
    all_text = "\n".join(d["content"] for d in docs)
    checks = {
        "documents returned": bool(docs),
        "no \\r characters": "\r" not in all_text,
        "no runs of 3+ blank lines": not re.search(r"\n{3,}", all_text),
        "page numbers in metadata": (not args.per_page) or all("page" in d["metadata"] for d in docs),
    }
    for name, ok in checks.items():
        print(f"  [{'OK' if ok else 'FAIL'}] {name}")


if __name__ == "__main__":
    main()