import pypdfium2 as pdfium #library that reads PDF files and exctracts text from them
from .base_loader import BaseLoader #abstract class for all loaders
import re #regex library for pattern matching

class PDFLoader(BaseLoader):
    """
    Extracts text from a PDF file.
    Two modes are supported:
    1. per_page=False (default): All text is concatenated into a single document
    2. per_page=True: Each page is returned as a separate document (useful for citing pages)
    Output: a list of documents, or [] if the PDF has no text
    (for example a PDF that only contains images and need OCR):
    {"content": <text>, "metadata": {...}, "source": <source>}
    """

    extensions = (".pdf",) #file extensions that this loader can handle
    file_type = "PDF" #name stored in the metadata {"filetype"}
    label = "PDF" #name used in log messages

     # 3 or more line breaks in a row (PDF extraction often leaves many empty lines)
    _BLANK_LINES_RE = re.compile(r"\n{3,}")

    def __init__(self, per_page=False):
        """
        Args:
            per_page (bool): If True, return one document per page. If False, return
            a single document with all pages concatenated.
        """
        self.per_page = per_page

    def load(self, file_path, source):
        """
        Read a PDF file and convert it into a list of documents.
        Args:
            file_path (str): The path to the PDF file.
            source (str): The source of the document (e.g., the file name).
        Returns:
            per_page=False: a list with one document (or an empty list if the PDF has no text)
            per_page=True: a list with one document per page (or an empty list if the
            PDF has no text)
        Metadata for each document:
            {"filetype": "PDF", "num_pages": <number of pages>, "page_number": <page number>}
        """
        #list with the cleaned text of every page ("" for pages with no text)
        pages = self._extract_pages(file_path)
        if not any (pages):
            return [] #no text found in any page, return an empty list
        # Metadata shared by all documents created from this file
        base_metadata = {"filetype": self.file_type, "num_pages": len(pages)}
        if self.per_page:
            # One document per page; pages without text are skipped.
            # {**base_metadata, ...} copies the shared metadata and adds the page number.
            return [
                {"content": text, "metadata": {**base_metadata, "page_number": number}, "source": source}
                for number, text in enumerate(pages, start=1) if text
            ]
        # Whole PDF as one document: join the pages with a blank line between
        # them, so the last word of a page does not stick to the first word of the next.
        content = "\n\n".join(text for text in pages if text)
        return [{"content": content, "metadata": base_metadata, "source": source}]

    def _extract_pages(self, file_path):
        """
        Extract and clean the text of every page
        Args: 
            file_path(str): Path of the PDF file
        Returns:
            A list of strings, one per page, in page order. A page without
            text gives an empty string, so the list index always matches the
            page position in the PDF.
        """
        pdf = pdfium.PdfDocument(file_path) #open the PDF file
        pages = []
        try:
            for page in pdf:
                textpage = page.get_textpage() #object holding the text of this page
                try:
                    text = textpage.get_text_range() #all text of the page as one string
                finally:
                    #release the page objects to prevent memory leaks when many PDFs are loaded.
                    textpage.close()
                    page.close()
                pages.append(self._clean_text(text))
        finally:
            #close the PDF 
            pdf.close()
        return pages

    def _clean_text(self, text):
        """
        Tidy the raw text of one page.

        Args:
            text: Text exactly as returned by pdfium.

        Returns:
            Text with "\\n" line endings (pdfium uses "\\r\\n"), no more than one
            blank line in a row, and no whitespace at the start or end.
        """
        text = text.replace("\r\n", "\n").replace("\r", "\n") # Windows/old-Mac line endings -> "\n"
         # Collapse long runs of blank lines into a single blank line
        text = self._BLANK_LINES_RE.sub("\n\n", text) 
        return text.strip()