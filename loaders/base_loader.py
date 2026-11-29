from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any

# A "document" is a plain dict. Every loader returns a list of them, with these keys:
#   "content"  (str)  : the extracted text
#   "metadata" (dict) : extra information (file type, page number, sheet name, ...)
#   "source"   (str)  : label showing where the text came from (usually a file path)
Document = dict[str, Any]

class BaseLoader(ABC):
    """
    Contract that every file-type loader (PDF, Markdown, Excel, ...) must follow.

    This class cannot be used directly (it is abstract). A subclass must:
      - set `extensions`, `file_type` and `label`
      - implement `load()`

    The loader for a file is then chosen with `can_load()`.
    """
    # File extensions handled by the loader: lowercase, with the dot, and always
    # a TUPLE, e.g. (".pdf",). Don't forget the trailing comma for a single value.
    extensions = ()
    # Value stored in each document's metadata (e.g. "PDF").
    file_type = ""
    # Short name used in log messages (e.g. "PDF").
    label = ""

    def can_load(self, file_path):
        """
        Check whether this loader supports a file, based on its extension.
        Args:
            file_path: Path or file name, e.g. "DATA/report.PDF".
        Returns:
            True if the file's extension (compared in lowercase) is in "extensions".
        """
        return os.path.splitext(file_path)[1].lower() in self.extensions

    @abstractmethod
    def load(self, file_path, source):
        """
        Read a file and convert it to documents. Every subclass must implement this.
        Args:
            file_path: Path used to open the file.
            source: Label stored in the documents' "source" key (usually the path relative to the DATA folder).
        Returns:
            A list of documents (see "Document" above). An empty list means the file had no usable content.
        """
        pass

