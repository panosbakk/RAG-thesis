"""
Debug a single Excel workbook: raw sheet stats vs what ExcelLoader returns.

Run from the project root:
    python3 test_excel_load.py Climate_Expert                 # part of a file name (searched in DATA)
    python3 test_excel_load.py path/to/file.xlsx              # or a direct path
    python3 test_excel_load.py Climate_Expert --sheet Strategy    # show full content of matching sheets
    python3 test_excel_load.py Climate_Expert --max-chars 1500    # smaller documents
    python3 test_excel_load.py Climate_Expert --keep-placeholders --keep-duplicates   # disable filters
"""

from __future__ import annotations  # lets `X | None` work on Python < 3.10

import argparse
import warnings
from pathlib import Path

import openpyxl

from loaders import ExcelLoader

warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")

DATA_DIR = Path(__file__).parent / "DATA"


def resolve_file(query: str) -> Path | None:
    """Find the workbook: direct path first, otherwise search inside DATA."""
    direct = Path(query)
    if direct.is_file():
        return direct

    matches = [
        p for p in DATA_DIR.rglob("*.xlsx")
        if query.lower() in p.name.lower() and not p.name.startswith("~$")
    ]
    if not matches:
        print(f"No .xlsx file found for '{query}' (looked in {DATA_DIR}).")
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


def count_raw_rows(sheet) -> int:
    """Number of rows with at least one non-empty cell (before any filtering)."""
    total = 0
    for row in sheet.iter_rows(values_only=True):
        if any(v is not None and str(v).strip() != "" for v in row):
            total += 1
    return total


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("file", help="file path, or part of an .xlsx name inside DATA")
    parser.add_argument("--sheet", help="print the full content of sheets whose name contains this text")
    parser.add_argument("--max-chars", type=int, default=3000, help="max document size (default 3000)")
    parser.add_argument("--keep-placeholders", action="store_true", help="do not drop counter/zero rows")
    parser.add_argument("--keep-duplicates", action="store_true", help="do not drop repeated rows")
    parser.add_argument("--include-hidden", action="store_true", help="also load hidden sheets")
    args = parser.parse_args()

    path = resolve_file(args.file)
    if path is None:
        return

    loader = ExcelLoader(
        max_chars=args.max_chars,
        skip_placeholder_rows=not args.keep_placeholders,
        drop_duplicate_rows=not args.keep_duplicates,
        include_hidden=args.include_hidden,
    )

    # 1. File and sheets -----------------------------------------------------
    section(f"1. FILE: {path}")
    print(f"Size: {path.stat().st_size / 1024:.0f} KB")

    workbook = openpyxl.load_workbook(str(path), data_only=True, read_only=True)
    sheet_stats = []
    try:
        print(f"Sheets: {len(workbook.sheetnames)}\n")
        print(f"  {'sheet':<34} {'state':<8} {'raw rows':>8} {'kept rows':>10}")
        for sheet in workbook.worksheets:
            raw_rows = count_raw_rows(sheet)
            kept_rows = len(loader._sheet_lines(sheet))
            sheet_stats.append((sheet.title, sheet.sheet_state, raw_rows, kept_rows))
            print(f"  {sheet.title[:33]:<34} {sheet.sheet_state:<8} {raw_rows:>8} {kept_rows:>10}")
    finally:
        workbook.close()

    # 2. Loader output ---------------------------------------------------------
    docs = loader.load(str(path), path.name)
    section("2. LOADER OUTPUT")
    print(f"Documents returned: {len(docs)}")
    print(f"Total chars       : {sum(len(d['content']) for d in docs)}\n")
    print(f"  {'sheet':<34} {'part':>5} {'chars':>6}  rows")
    for d in docs:
        m = d["metadata"]
        print(f"  {m['sheet'][:33]:<34} {m['part']:>2}/{m['parts']:<2} {len(d['content']):>6}  "
              f"{m['row_start']}-{m['row_end']}")

    skipped = [name for name, state, raw, kept in sheet_stats
               if name not in {d["metadata"]["sheet"] for d in docs}]
    if skipped:
        print(f"\nSheets with no document: {skipped}")

    # 3. Full content of chosen sheets -------------------------------------------
    if args.sheet:
        section(f"3. CONTENT of sheets matching '{args.sheet}'")
        matches = [d for d in docs if args.sheet.lower() in d["metadata"]["sheet"].lower()]
        if not matches:
            print("No document matches that sheet name.")
        for d in matches:
            print(f"--- source: {d['source']}")
            print(f"--- metadata: {d['metadata']}")
            print(d["content"])
            print()
    else:
        section("3. FIRST DOCUMENT (use --sheet NAME to see others)")
        if docs:
            print(f"source  : {docs[0]['source']}")
            print(f"metadata: {docs[0]['metadata']}\n")
            print(docs[0]["content"][:1500])

    # 4. Checks ----------------------------------------------------------------------
    section("4. CHECKS")
    errors = ("#DIV/0!", "#NUM!", "#N/A", "#VALUE!", "#REF!", "#NAME?")
    oversized = [d["source"] for d in docs if len(d["content"]) > args.max_chars * 1.5]
    checks = {
        "documents returned": bool(docs),
        "no empty documents": all(d["content"].strip() for d in docs),
        "every document starts with 'File:'": all(d["content"].startswith("File:") for d in docs),
        "no formula error values (#DIV/0! ...)": not any(e in d["content"] for d in docs for e in errors),
        f"no document much larger than {args.max_chars} chars": not oversized,
    }
    for name, ok in checks.items():
        print(f"  [{'OK' if ok else 'FAIL'}] {name}")
    for src in oversized:
        print(f"      oversized: {src}")


if __name__ == "__main__":
    main()