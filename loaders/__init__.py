from pathlib import Path
import inspect
import logging
from .base_loader import BaseLoader
from .excel_loader import ExcelLoader
from .markdown_loader import MarkdownLoader
from .pdf_loader import PDFLoader

logger = logging.getLogger(__name__)
SUPPORTED_EXTENSIONS = {".pdf", ".md", ".xlsx"}


def _get_loader_for_extension(suffix):
    """
    Return a loader instance corresponding to a file extension.

    Args:
        suffix: Lowercase file extension including leading dot (e.g. '.pdf').

    Returns:
        Loader instance or None if the extension is unsupported.
    """
    if suffix == ".pdf":
        return PDFLoader()
    if suffix == ".md":
        return MarkdownLoader()
    if suffix == ".xlsx":
        return ExcelLoader()
    return None


def _normalize_loaded_items(loaded, rel_source):
    """
    Normalize outputs returned by a document loader into standard dictionaries.

    Args:
        loaded: Raw output returned by loader.load(path).
        rel_source: Relative path of the source file inside the dataset directory.

    Returns:
        List of dictionaries with 'source', 'content', and 'metadata' keys.
    """
    if loaded is None:
        return []

    items = loaded if isinstance(loaded, list) else [loaded]
    normalized = []

    for item in items:
        if isinstance(item, dict):
            content = item.get("content") or item.get("text") or ""
            metadata = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
            source = item.get("source") or rel_source
        else:
            content = getattr(item, "content", None) or getattr(item, "text", None) or str(item)
            metadata = getattr(item, "metadata", {}) if isinstance(getattr(item, "metadata", {}), dict) else {}
            source = getattr(item, "source", None) or rel_source

        if content and content.strip():
            normalized.append(
                {
                    "source": source,
                    "content": content,
                    "metadata": metadata,
                }
            )

    return normalized





def load_files(data_dir, recursive=True, max_files=None, extensions=None):
    """
    Load supported documents from a directory, optionally limiting the number of files.

    Args:
        data_dir: Path to the directory containing dataset files.
        recursive: Whether to search subdirectories recursively.
        max_files: Optional maximum number of matching files to load.
        extensions: Optional collection of allowed file extensions (e.g. {'.pdf', '.md'}).

    Returns:
        List of normalized document dictionaries.
    """
    root = Path(data_dir)
    if not root.exists() or not root.is_dir():
        logger.warning("Dataset directory does not exist or is not a directory: %s", root)
        return []

    allowed_exts = {ext.lower() for ext in (extensions or SUPPORTED_EXTENSIONS)}
    iterator = root.rglob("*") if recursive else root.glob("*")
    files = sorted(p for p in iterator if p.is_file() and p.suffix.lower() in allowed_exts)

    if max_files is not None:
        files = files[:max_files]

    selected_sources = [str(p.relative_to(root)) for p in files]
    logger.info(
        "Selected %d file(s) from %s (max_files=%s): %s",
        len(files),
        root,
        max_files,
        selected_sources,
    )

    documents = []
    for file_path in files:
        loader = _get_loader_for_extension(file_path.suffix.lower())
        if loader is None:
            continue

        rel_source = str(file_path.relative_to(root))
        sig = inspect.signature(loader.load)
        params = [
            p for p in sig.parameters.values()
            if p.kind in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        ]

        if len(params) >= 2:
            first_name = params[0].name.lower()
            if "source" in first_name and "path" not in first_name and "file" not in first_name:
                loaded = loader.load(rel_source, str(file_path))
            else:
                loaded = loader.load(str(file_path), rel_source)
        else:
            loaded = loader.load(str(file_path))

        normalized = _normalize_loaded_items(loaded, rel_source)
        logger.debug("Loaded %d item(s) from %s", len(normalized), rel_source)
        documents.extend(normalized)

    return documents