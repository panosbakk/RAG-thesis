"""
Debug a single Markdown file: shows every stage of what MarkdownLoader does.

Run from the project root:
    python test_load_md.py "Integration in Climate Risk Management.md"
    python test_load_md.py Scoping                # partial name is fine (searched in DATA)
    python test_load_md.py path/to/file.md        # or a direct path
    python test_load_md.py Scoping --no-clean     # see the result without body cleaning
"""

from __future__ import annotations  # lets `Path | None` work on Python < 3.10

import argparse
import re
from pathlib import Path
from pprint import pprint

from loaders import MarkdownLoader

DATA_DIR = Path(__file__).parent / "DATA"


def resolve_file(query: str) -> Path | None:
    """Find the .md file: direct path first, otherwise search inside DATA."""
    direct = Path(query)
    if direct.is_file():
        return direct

    matches = [p for p in DATA_DIR.rglob("*.md") if query.lower() in p.name.lower()]
    if not matches:
        print(f"No .md file found for '{query}' (looked in {DATA_DIR}).")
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("file", help="file path, or part of a file name inside DATA")
    parser.add_argument("--no-clean", action="store_true", help="disable body cleaning")
    args = parser.parse_args()

    path = resolve_file(args.file)
    if path is None:
        return

    loader = MarkdownLoader(clean=not args.no_clean)

    # 1. Raw file --------------------------------------------------------
    raw = path.read_text(encoding="utf-8", errors="replace")
    section(f"1. RAW FILE: {path}")
    print(f"{len(raw)} chars, {raw.count(chr(10)) + 1} lines")
    print()
    print(raw)

    # 2. Front matter ----------------------------------------------------
    body, header = loader._split_frontmatter(raw)
    section("2. FRONT MATTER (parsed by YAML)")
    if header:
        for key, value in header.items():
            print(f"  {key!r:15} -> {value!r}  ({type(value).__name__})")
    else:
        print("  No front matter found (or it could not be parsed).")

    # 3. Normalized metadata --------------------------------------------
    section("3. NORMALIZED METADATA (what is stored on the document)")
    pprint({**loader._normalize_metadata(header), "file_type": loader.file_type})

    # 4. Body cleaning ---------------------------------------------------
    section("4. BODY CLEANING")
    print(f"Body before cleaning: {len(body)} chars")
    images = loader._IMAGE_RE.findall(body)
    videos = loader._VIDEO_RE.findall(body)
    links = loader._LINK_RE.findall(re.sub(loader._IMAGE_RE, "", body))
    print(f"  images found      : {len(images)}")
    for i in images[:5]:
        print(f"      {i[:90]}")
    print(f"  video lines found : {len(videos)}")
    print(f"  links found       : {len(links)}  (URL removed, text kept)")
    for t in links[:5]:
        print(f"      text kept: {t!r}")

    cleaned = loader._clean_body(body) if loader.clean else body
    print(f"Body after cleaning : {len(cleaned)} chars "
          f"({'cleaning disabled' if not loader.clean else f'{len(body) - len(cleaned)} chars removed'})")

    # 5. Final document --------------------------------------------------
    docs = loader.load(str(path), path.name)
    section("5. FINAL DOCUMENT returned by loader.load()")
    print(f"Number of documents: {len(docs)}")
    for doc in docs:
        print(f"source  : {doc['source']}")
        print(f"metadata: {doc['metadata']}")
        print("--- content ---")
        print(doc["content"])

    # 6. Checks ----------------------------------------------------------
    section("6. CHECKS")
    content = docs[0]["content"] if docs else ""
    checks = {
        "document returned": bool(docs),
        "front matter removed from content": not content.lstrip().startswith("---"),
        "no markdown link URLs left": "](http" not in content,
        "no image syntax left": "![" not in content,
        "no \\r characters": "\r" not in content,
    }
    for name, ok in checks.items():
        print(f"  [{'OK' if ok else 'FAIL'}] {name}")


if __name__ == "__main__":
    main()