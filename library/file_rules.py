"""Rules for book files: size, extension, real content and checksum."""
import hashlib
import uuid
import zipfile

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from rest_framework.exceptions import ValidationError

ALLOWED_TYPES = ("pdf", "epub")
# Protects the server against "zip bomb" EPUB files.
MAX_EPUB_UNPACKED_BYTES = 200 * 1024 * 1024
MAX_EPUB_ENTRIES = 5000


def book_storage():
    """Book files are kept outside any public folder (LF-16)."""
    return FileSystemStorage(location=settings.BASE_DIR / "private_media")


def book_path(instance, filename):
    """A random name: the name sent by the user is never used on disk."""
    return f"books/{uuid.uuid4().hex}.{instance.file_type}"


def upload_rules():
    return {"max_size_bytes": settings.MAX_BOOK_FILE_BYTES,
            "allowed_extensions": list(ALLOWED_TYPES)}


def _fail(message):
    raise ValidationError({"file": [message]})


def _real_type(upload):
    """Returns "pdf", "epub" or None, based on the content of the file."""
    upload.seek(0)
    if upload.read(5) == b"%PDF-":
        return "pdf"
    try:
        upload.seek(0)
        with zipfile.ZipFile(upload) as book:
            entries = book.infolist()
            if (len(entries) > MAX_EPUB_ENTRIES or sum(
                    e.file_size for e in entries) > MAX_EPUB_UNPACKED_BYTES):
                _fail("The EPUB file is too large when unpacked.")
            mimetype = book.getinfo("mimetype")
            if (mimetype.file_size < 100
                    and book.read(mimetype).strip() == b"application/epub+zip"):
                return "epub"
    except (zipfile.BadZipFile, KeyError, RuntimeError, NotImplementedError):
        return None
    return None


def check_book_file(upload):
    """Returns the real type of the file or raises a clear error."""
    limit = settings.MAX_BOOK_FILE_BYTES
    if upload.size == 0:
        _fail("The file is empty.")
    if upload.size > limit:
        _fail(f"The file must be at most {limit // (1024 * 1024)} MB.")
    extension = upload.name.rsplit(".", 1)[-1].lower()
    if "." not in upload.name or extension not in ALLOWED_TYPES:
        _fail("Only .pdf and .epub files are allowed.")
    real_type = _real_type(upload)
    if real_type != extension:
        _fail(f"The content of the file is not a valid {extension.upper()}.")
    upload.seek(0)
    return real_type


def checksum(upload):
    digest = hashlib.sha256()
    for chunk in upload.chunks():
        digest.update(chunk)
    upload.seek(0)
    return digest.hexdigest()
