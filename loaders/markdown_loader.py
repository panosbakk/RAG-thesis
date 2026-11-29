import re #regex module
import yaml #yaml module for parsing frontmatter
from .base_loader import BaseLoader ##abstract class for all loaders

class MarkdownLoader(BaseLoader):
    """
    Loads a Markdown file, and turns it into a document.
    What it does:
    - Splits the optional YAML frontmatter at the top of the file from the body text.
    - Stores the frontmatter as metadata, and the body as content.
    - Optionally cleans the text (removes images, videos, and links).

    Output: a list with one document (or an empty list if the file has no text):
    {"content": <text>, "metadata": {<frontmatter>, "filetype": "Markdown"}, "source": <source>}
    """

    # Class attributes required by the BaseLoader abstract class
    extensions = (".md", ".markdown")
    file_type = "Markdown"
    label = "Markdown"

    # Regex patterns for parsing the Markdown file

        # Front matter block at the very start of the file:
    #   ---
    #   key: value
    #   ---
    # `\ufeff?` allows an invisible BOM character before the first "---".
    # re.DOTALL lets "." match line breaks, so the block can span many lines.
    _FRONTMATTER_RE = re.compile(r"^\ufeff?---\s*\n(.*?)\n---\s*\n", re.DOTALL)

    # Cleaning patterns, applied in the order they are listed here.
    # Order matters: images must go first, otherwise their "[...](...)" part
    # would be mistaken for a normal link.
    _IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")                         # ![alt](url)  -> removed
    _VIDEO_RE = re.compile(r"^\[YouTube video player\]\(.*\)\s*$", re.M)    # a whole embedded-video line -> removed
    _EMPTY_LINK_RE = re.compile(r"\[\s*\]\([^)]*\)")                        # [](url), what is left of a linked image -> removed
    _LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]*\)")                         # [text](url)  -> text
    _BLANK_LINES_RE = re.compile(r"\n{3,}")                                 # 3+ line breaks in a row -> one blank line

    def __init__(self, clean=True):
        """
        Args: clean (bool): If True, remove images, videos, and links from the text. If False, keep them.
        """
    
        self.clean = clean #if true, remove images, videos, and links from the text

    def load(self, file_path, source):
        """
        Reads a Markdown file and converts it into document.
        Args:
            file_path (str): The path to the Markdown file.
            source (str): The source of the document (e.g., the file name).
        Returns:
            A list with one document (or an empty list if the file has no text)
        """
        #errors="replace" ensures that any invalid characters in the file are replaced with a placeholder character (like '?'), rather than raising an error. This is useful for handling files that may contain unexpected or non-standard characters.
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            raw = f.read() #read the entire content of the file into a string variable called raw
            body, frontmatter = self._split_frontmatter(raw) #separate the frontmatter and body of the Markdown file using the _split_frontmatter method
            if self.clean: #optional cleanup of the body text (removes images, videos, and links) using the _clean_body method
                body = self._clean_body(body)
            if not body: #nothing left to index -> no documents
                return []

            #Header fields are converted into metadata,
            #"filetype" is added last, so it cant be overwritten by a frontmatter field of the same name. The metadata is then combined with the body text and source to create a document dictionary, which is returned as a list containing one document.
            metadata = {**self._normalize_metadata(frontmatter), "filetype": self.file_type}
            return [{"content": body, "metadata": metadata, "source": source}]

    def _split_frontmatter(self, raw):
        """
        Split the raw text into frontmatter and body.
        Args:
            raw (str): The raw text of the Markdown file.
        Returns:
            A tuple of (body, frontmatter), where body is the text after the frontmatter
            and frontmatter is a dictionary of the parsed frontmatter. {} if there is no frontmatter or if it cannot be parsed.
        """
        match = self._FRONTMATTER_RE.match(raw)
        if not match:
            #No header found, return the text body
            return raw.strip(), {}
        try:
            # group(1) is the text between the two "---" lines, which is parsed as YAML into a dictionary. 
            # If the YAML cannot be parsed, an empty dictionary is returned.
            header = yaml.safe_load(match.group(1)) or {}
            if not isinstance(header, dict):
                header = {} #valid YAML but no "key: value" pairs
        except yaml.YAMLError:
            header = {} #broken YAML, ignore it, but still remove it from the body
        # Everything after the frontmatter block is returned as the body text, with leading and trailing whitespace removed. 
        # The frontmatter dictionary is returned as the second element of the tuple.
        return raw[match.end():].strip(), header

    def _clean_body(self, body):
        """
        Remove images, videos, and links from the body text.
        Args:
            body (str): The body text of the Markdown file.
        Returns:
            The cleaned body text, with images, videos, and links removed.
        """
        body = self._IMAGE_RE.sub("", body)           # drop ![alt](url)
        body = self._VIDEO_RE.sub("", body)           # drop the YouTube embed line
        body = self._EMPTY_LINK_RE.sub("", body)      # drop leftovers like [](url)
        body = self._LINK_RE.sub(r"\1", body)         # [text](url) -> text (\1 = the text)
        body = self._BLANK_LINES_RE.sub("\n\n", body)  # collapse long runs of blank lines
        return body.strip()
    
    @staticmethod
    def _normalize_metadata(header):
        """
        Convert header values to simple types (str, int, float, bool).
        Many vector stores (e.g. Chroma) reject lists/None/dates as metadata.
        Lists such as `hierarchy` become "A > B > C".
        Args:
            header (dict): dict parsed from YAML frontmatter
        Returns:
            A new dictionary with string keys and simple values.
        """
        clean = {}
        for key, value in header.items():
            if isinstance(value, list):
                # ["A", "B"] -> "A > B"
                value = " > ".join(str(v) for v in value)
            elif value is None:
                 # "key:" with no value -> empty string
                value = ""
            elif not isinstance(value, (str, int, float, bool)):
                value = str(value)  # e.g. dates parsed by YAML
            clean[str(key)] = value # keys are always stored as strings
        return clean
