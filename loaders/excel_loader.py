from .base_loader import BaseLoader #abstract class that every loader inherits
import openpyxl # library to read .xlsx files
import re # regex library
import os 

class ExcelLoader(BaseLoader):
    """
    Loads an .xlsx workbook as readable text, one document per sheet.

    Designed for form / worksheet style workbooks (questions, instructions,
    column headings, mostly empty numbered rows). A sheet becomes text like:

        File: Climate_Expert_Excel_Feb22.xlsx | Sheet: 4a - Strategy
        Adaptation strategy
        # | Adaptation measure / Opportunity | Prio | ...

    How rows are turned into text:
      - empty cells are skipped and the other cells of a row are joined with " | "
      - placeholder rows (only a counter and default 0/1 values) are dropped
      - formula errors such as #DIV/0! count as empty cells
      - identical rows repeated in one sheet are kept only once
      - a long sheet is split into several documents of about `max_chars`
        characters, and each one starts with the same "File | Sheet" line

    Output: a list of documents:
        {"source": <label>, "content": <text>, "metadata": {...}}
    """
    # class attributes required by BaseLoader
    extensions = (".xlsx") # the file extension this loader can handle
    file_type = "Excel" # the metadata value stored in the {"filetype"} metadata
    label = "Excel" # the label for logs

     # Error values that Excel formulas can leave in a cell. The loader treats
    # them as empty cells. (Only the keys are used; the values are descriptions.)
    _ERROR_VALUES_ = {
        "#DIV/0!": "Division by zero error",
        "#N/A": "Value not available",
        "#NAME?": "Invalid name error",
        "#NULL!": "Null error",
        "#NUM!": "Number error",
        "#REF!": "Reference error",
        "#VALUE!": "Value error"
    }

    def __init__(self, max_chars=3000, skip_placeholder_rows=True, drop_duplicate_rows=True, include_hidden=False):
        """
        Args:
            max_chars: Approximate maximum size of one document. A sheet larger than this is split between rows (a row is never cut in the middle).
            skip_placeholder_rows: If True, drop rows made only of a counter and default 0/1 values (the "#" column of a blank form).
            drop_duplicate_rows: If True, keep only the first copy of identical rows inside the same sheet.
            include_hidden: If True, also load hidden sheets.
        """
        self.max_chars = max_chars
        self.skip_placeholder_rows = skip_placeholder_rows
        self.drop_duplicate_rows = drop_duplicate_rows
        self.include_hidden = include_hidden
        
    def load(self, file_path, source):
        """
        Read an Excel workbook and convert every sheet to documents.

        Args:
            file_path: Path used to open the .xlsx file.
            source:    Label stored in the documents (usually the path relative to DATA).

        Returns:
            A list of documents. Each document has:
              "source":  "<source> - <sheet name>" (plus the row range if the sheet was split)
              "content": the text of the sheet (or of one part of it)
              "metadata": {"filetype", "sheet", "part", "parts", "row_start", "row_end"}
            Sheets with no useful content produce no document.
        """
        # data_only=True : read the last calculated value of formulas, not the formula itself
        # read_only=True : faster, uses less memory and skips images/drawings
        workbook = openpyxl.load_workbook(file_path, data_only=True, read_only=True)
        documents = []
        try:
            for sheet in workbook.worksheets:
                #skip hidden sheets unless the user asked them
                if sheet.sheet_state != 'visible' and not self.include_hidden:
                    continue
                documents.extend(self._load_sheet(sheet, source))
        finally:
            # always close the workbook
            workbook.close()
        return documents

    def _load_sheet(self, sheet, source):
        """
        Convert one worksheet into one or more documents.

        Args:
            sheet:  openpyxl worksheet.
            source: Label of the file (used in the header and in the source field).

        Returns:
            A list of documents (empty if the sheet has no useful rows).
        """
        # [(row number, "cell | cell | ..."), ...] for the rows worth keeping
        lines = self._sheet_lines(sheet)
        if not lines:
            return []
        # First line of every document: tells which file and sheet the text is from
        header = f"File: {os.path.basename(source)} | Sheet: {sheet.title}"
        # Group the rows into parts that fit in max_chars (the header takes some of that space)
        parts = self._split_lines(lines, budget=self.max_chars - len(header))
        documents = []
        for number, part in enumerate(parts, start=1):
            # Excel row numbers of the first and last row in this part
            raw_start, raw_end = part[0][0], part[-1][0]
            label = f"{source} - {sheet.title}"
            if len(parts) > 1:
                # A split sheet: add the row range so each part has a distinct source
                label += f"(rows {raw_start}-{raw_end})"
            documents.append({
                "source": label,
                "content": header + "\n" + "\n".join(text for _, text in part),
                "metadata": {
                    "filetype": self.file_type,
                    "sheet": sheet.title,
                    "part": number, # which part of the sheet this is (1, 2, ...)
                    "parts": len(parts), # how many parts the sheet was split into
                    "row_start": raw_start,
                    "row_end": raw_end
                },
            })
        return documents

    def _sheet_lines(self, sheet):
        """
        Turn the rows of a sheet into text lines, dropping the useless ones.

        Args:
            sheet: openpyxl worksheet.

        Returns:
            A list of (excel_row_number, text) tuples, where text is the
            non-empty cells of the row joined with " | ".
        """
        lines = []
        seen_rows = set() # texts already added, used to drop repeated rows
        # start=1 so the number matches the row number shown in Excel
        for row_num, row in enumerate(sheet.iter_rows(values_only=True), start=1):
            # Clean every cell, then drop the empty ones
            cells = [self._clean_cell(value) for value in row]
            cells = [c for c in cells if c]
            if not cells:
                continue # completely empty row
            # Drop rows that only hold a counter / default values
            if self.skip_placeholder_rows and self._is_placeholder(cells):
                continue
            text = " | ".join(cells)
            # Drop a row identical to one already kept in this sheet
            if self.drop_duplicate_rows:
                if text in seen_rows:
                    continue
                seen_rows.add(text)
            lines.append((row_num, text))
        return lines

    @staticmethod
    def _is_placeholder(cells):
        """
        Decide whether a row carries no information.
        A row is a placeholder when it has no text at all, only whole numbers,
        and at most one of them is greater than 1. That is the "#" counter of a
        blank form, or default values (0 / 1) in an empty calculation grid.
        A row with any text, or with two or more numbers above 1, is kept.
        Args:
            cells: The non-empty, cleaned cell texts of one row.
        Returns:
            True if the row should be dropped.
        """
        # Any non-numeric cell means the row has real content
        if not all(c.isdigit() for c in cells):
            return False
        # Numbers only: placeholder if at most one value is bigger than 1
        return sum(int(c) > 1 for c in cells) <= 1

    @staticmethod
    def _clean_cell(value):
        """
        Convert a cell value to tidy text.
        Args:
            value: Raw cell value from openpyxl (str, int, float, date, None, ...).
        Returns:
            A clean string, or "" for empty cells and Excel error values.
        """
        if value is None:
            return "" #empty cell
        # Formula errors such as #DIV/0! are not real content
        if isinstance(value, str) and value.strip() in ExcelLoader._ERROR_VALUES_:
            return ""
        # Excel stores some whole numbers as floats: 1.0 -> 1
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        # Normalize line breaks with "\n"
        text = str(value).replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t]+", " ", text)                    # runs of spaces -> ONE SPACE
        text = re.sub(r" *\n *", "\n", text)                   # trim spaces around line breaks
        text = re.sub(r"^ü ", "- ", text, flags=re.MULTILINE)  # Wingdings bullet "ü"
        return text.strip()

    @staticmethod
    def _split_lines(lines, budget):
        """
        Group rows into parts of about `budget` characters.
        A row is never split: if adding the next row would go over the budget,
        a new part is started. A single row longer than the budget gets a part
        of its own.
        Args:
            lines:  List of (row_number, text) tuples, in sheet order.
            budget: Maximum number of characters per part.
        Returns:
            A list of parts; each part is a list of (row_number, text) tuples.
        """
        parts = []
        current_part = []
        size = 0 # characters in the current page (+1 per row for the line break)
        for row_num, text in lines:
            # current part is full -> close it and start a new one
            if current_part and size + len(text) + 1 > budget:
                parts.append(current_part)
                current_part = []
                size = 0
            current_part.append((row_num, text))
            size += len(text) + 1
        if current_part:
            parts.append(current_part) #add the last unfinished part
        return parts