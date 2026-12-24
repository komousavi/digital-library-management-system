"""Extracts the text of a book file and records the result (LF-12, LF-13)."""
import html
import logging
import re
import zipfile

from django.utils import timezone
from pypdf import PdfReader

from .models import ResourceFile

logger = logging.getLogger(__name__)

MAX_TEXT_CHARS = 2_000_000


class ProcessingError(Exception):
    """An error whose message is safe to show to the librarian."""


def _pdf_text(stream):
    reader = PdfReader(stream)
    if reader.is_encrypted:
        raise ProcessingError("The PDF is password protected.")
    if not reader.pages:
        raise ProcessingError("The PDF has no pages.")
    parts, length = [], 0
    for page in reader.pages:
        parts.append(page.extract_text() or "")
        length += len(parts[-1])
        if length >= MAX_TEXT_CHARS:
            break
    return "\n".join(parts)


def _epub_text(stream):
    with zipfile.ZipFile(stream) as book:
        pages = [name for name in book.namelist()
                 if name.lower().endswith((".xhtml", ".html", ".htm"))]
        if not pages:
            raise ProcessingError("The EPUB has no readable pages.")
        parts, length = [], 0
        for name in pages:
            markup = book.read(name).decode("utf-8", errors="ignore")
            parts.append(html.unescape(re.sub(r"<[^>]*>", " ", markup)))
            length += len(parts[-1])
            if length >= MAX_TEXT_CHARS:
                break
    return " ".join(parts)


def process_file(book_file):
    """Runs the extraction. A failure is recorded, never raised."""
    book_file.status = ResourceFile.Status.PROCESSING
    book_file.error_message = ""
    book_file.save(update_fields=["status", "error_message"])
    try:
        with book_file.file.open("rb") as stream:
            extract = _pdf_text if book_file.file_type == "pdf" else _epub_text
            text = extract(stream)
        # A scanned book has no text: that is a success with empty text.
        book_file.extracted_text = text.replace("\x00", "").strip()[
            :MAX_TEXT_CHARS]
        book_file.status = ResourceFile.Status.SUCCEEDED
    except ProcessingError as error:
        book_file.status = ResourceFile.Status.FAILED
        book_file.error_message = str(error)
    except Exception:
        logger.exception("Processing of file %s failed", book_file.pk)
        book_file.status = ResourceFile.Status.FAILED
        book_file.error_message = "The file is damaged and cannot be read."
    book_file.processed_at = timezone.now()
    book_file.save(update_fields=[
        "status", "error_message", "extracted_text", "processed_at"])
    return book_file
