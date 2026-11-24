import os 
import openpyxl
import pypdfium2 as pdfium
import hashlib
import re
import warnings

warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")


def _strip_yaml_frontmatter(md_text: str) -> tuple[str, dict]:
    """Αφαιρεί το --- YAML --- header από Markdown και επιστρέφει (καθαρό_κείμενο, metadata)."""
    meta: dict = {}
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", md_text, flags=re.DOTALL)
    if not match:
        return md_text, meta

    yaml_block = match.group(1)
    for line in yaml_block.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")

    body = md_text[match.end() :].strip()
    return body, meta

def load_pdf(filepath: str) -> str:
    pdf = pdfium.PdfDocument(filepath)
    full_text = ""
    try:
        for page in pdf:
            textpage = page.get_textpage()
            text = textpage.get_text_range()
            textpage.close()
            page.close()
            if text:
                full_text += text + "\n"
    finally:
        pdf.close()
    return full_text.strip()

def load_md_file(filepath: str) -> tuple[str, dict]:
    with open(filepath, "r", encoding="utf-8", errors="replace") as f:
        raw = f.read()
    return _strip_yaml_frontmatter(raw)


def _compute_rows_per_block(num_cols: int, base_rows: int = 20) -> int:
    if num_cols <= 0:
        return base_rows
    if num_cols >= 35:
        return 4
    if num_cols >= 20:
        return 6
    if num_cols >= 10:
        return 10
    return base_rows


def _detect_header_row(rows: list[tuple[int, list[str]]]) -> tuple[int, list[str]]:
    for idx, (r_num, cells) in enumerate(rows):
        non_empty = [c for c in cells if c != ""]
        if len(non_empty) >= 2:
            headers = [
                f"{c} (col {i + 1})" if c else f"Col_{i + 1}"
                for i, c in enumerate(cells)
            ]
            return idx, headers

    # Fallback αν υπάρχει μόνο μία μη-κενή γραμμή ή μία στήλη
    r_num, first_cells = rows[0]
    headers = [c if c else f"Col_{i + 1}" for i, c in enumerate(first_cells)]
    return 0, headers


def load_xlsx_file(filepath: str, filename: str, max_rows_per_block: int = 20) -> list[dict]:
    docs: list[dict] = []
    wb = openpyxl.load_workbook(filename=filepath, data_only=True, read_only=True)

    try:
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            non_empty_rows: list[tuple[int, list[str]]] = []

            for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
                cells = ["" if v is None else str(v).strip() for v in row]
                if any(c != "" for c in cells):
                    non_empty_rows.append((row_idx, cells))

            if not non_empty_rows:
                continue

            header_pos, headers = _detect_header_row(non_empty_rows)
            data_rows = non_empty_rows[header_pos + 1 :]

            # Αν δεν υπάρχουν γραμμές κάτω από το header, κράτα το ίδιο το header row ως δεδομένο
            if not data_rows:
                data_rows = [non_empty_rows[header_pos]]

            # Υπολογισμός μέγιστου πλάτους στηλών στο sheet
            max_col_len = max(len(headers), max((len(r) for _, r in data_rows), default=0))
            if len(headers) < max_col_len:
                headers.extend(
                    f"Col_{i + 1}" for i in range(len(headers), max_col_len)
                )

            rows_per_block = _compute_rows_per_block(max_col_len, base_rows=max_rows_per_block)
            active_headers = [h for h in headers if not h.startswith("Col_")] or headers

            for start in range(0, len(data_rows), rows_per_block):
                batch = data_rows[start : start + rows_per_block]
                block_lines: list[str] = [
                    f"File: {filename} | Sheet: {sheet_name}",
                    "Headers: " + " | ".join(active_headers),
                ]

                for r_idx, cells in batch:
                    padded = (cells + [""] * max_col_len)[:max_col_len]
                    pairs = [
                        f"{headers[col_i]}: {padded[col_i]}"
                        for col_i in range(max_col_len)
                        if padded[col_i] != ""
                    ]
                    if pairs:
                        block_lines.append(f"Row {r_idx}: " + " ; ".join(pairs))

                # Αν σε ένα batch δεν βγήκε καμία γραμμή με pairs, μην βγάζεις άδειο block
                if len(block_lines) <= 2:
                    continue

                row_start = batch[0][0]
                row_end = batch[-1][0]
                source_label = (
                    f"{filename} [{sheet_name} | rows {row_start}-{row_end}]"
                    if row_start != row_end
                    else f"{filename} [{sheet_name} | row {row_start}]"
                )

                docs.append({
                    "source": source_label,
                    "text": "\n".join(block_lines).strip(),
                    "file_type": "xlsx",
                    "sheet": sheet_name,
                    "row_start": row_start,
                    "row_end": row_end,
                })

    finally:
        wb.close()

    return docs


def load_files(folder_path: str, recursive: bool = True) -> list[dict]:
    documents = []
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)
        print(f"Directory `{folder_path}` created. Please put inside your PDF/MD/XLSX files.")
        return documents

    supported_exts = {".pdf", ".md", ".xlsx"}

    if recursive:
        walk_items = []
        for root, _, files in os.walk(folder_path, followlinks=True):
            for filename in sorted(files):
                filepath = os.path.join(root, filename)
                rel_source = os.path.relpath(filepath, folder_path).replace("\\", "/")
                walk_items.append((filepath, filename, rel_source))
    else:
        walk_items = []
        for filename in sorted(os.listdir(folder_path)):
            filepath = os.path.join(folder_path, filename)
            if os.path.isfile(filepath):
                walk_items.append((filepath, filename, filename))

    seen_hashes = set()  # 1. Ορίζεται ΠΡΙΝ το for loop

    for filepath, filename, rel_source in walk_items:
        ext = os.path.splitext(filename)[1].lower()
        if ext not in supported_exts:
            continue

        try:
            if ext == ".pdf":
                full_text = load_pdf(filepath)
                if not full_text.strip():
                    print(f"[Warning] {rel_source} contained no extractable text.")
                    continue

                # 2. Έλεγχος duplicate ΑΦΟΥ διαβαστεί το κείμενο
                content_hash = hashlib.md5(full_text.encode("utf-8")).hexdigest()
                if content_hash in seen_hashes:
                    print(f"[Skipped Duplicate] {rel_source}")
                    continue
                seen_hashes.add(content_hash)

                documents.append({"source": rel_source, "text": full_text, "file_type": "pdf"})
                print(f"[Loaded PDF] {rel_source} ({len(full_text)} characters)")

            elif ext == ".md":
                full_text, md_meta = load_md_file(filepath)  # αν χρησιμοποίησες το frontmatter strip
                if not full_text.strip():
                    print(f"[Warning] {rel_source} was empty.")
                    continue

                content_hash = hashlib.md5(full_text.encode("utf-8")).hexdigest()
                if content_hash in seen_hashes:
                    print(f"[Skipped Duplicate] {rel_source}")
                    continue
                seen_hashes.add(content_hash)

                doc_entry = {"source": rel_source, "text": full_text, "file_type": "md"}
                if md_meta:
                    doc_entry["metadata"] = md_meta
                documents.append(doc_entry)
                print(f"[Loaded MD] {rel_source} ({len(full_text)} characters)")

            elif ext == ".xlsx":
                xlsx_docs = load_xlsx_file(filepath, rel_source)
                if not xlsx_docs:
                    print(f"[Warning] {rel_source} contained no data.")
                    continue

                # Hash ολόκληρου του xlsx περιεχομένου για να πιάσει τυχόν διπλότυπο αρχείο
                combined_xlsx = "\n".join(d["text"] for d in xlsx_docs)
                content_hash = hashlib.md5(combined_xlsx.encode("utf-8")).hexdigest()
                if content_hash in seen_hashes:
                    print(f"[Skipped Duplicate] {rel_source}")
                    continue
                seen_hashes.add(content_hash)

                documents.extend(xlsx_docs)
                total_chars = sum(len(d["text"]) for d in xlsx_docs)
                print(f"[Loaded XLSX] {rel_source} -> {len(xlsx_docs)} sheet blocks ({total_chars} chars)")

        except Exception as e:
            print(f"[Error] Failed to read {rel_source}: {e}")

    return documents