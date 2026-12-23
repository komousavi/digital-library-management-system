"""Rules for the "add new book" form: ISBN, publication year and cover image."""
import uuid
import warnings

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils import timezone
from PIL import Image
from rest_framework.exceptions import ValidationError

# ------------------------------------------------------------------- ISBN
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "0123456789" * 2)


def clean_isbn(value):
    """Returns the ISBN without hyphens and spaces. Empty stays empty."""
    isbn = value.translate(_DIGITS).replace("-", "").replace(" ", "").upper()
    if not isbn:
        return ""
    if not (_is_isbn10(isbn) or _is_isbn13(isbn)):
        raise ValidationError("Enter a valid ISBN-10 or ISBN-13.")
    return isbn


def _is_isbn10(isbn):
    if len(isbn) != 10 or not isbn[:9].isdecimal():
        return False
    if not (isbn[9].isdecimal() or isbn[9] == "X"):
        return False
    digits = [10 if c == "X" else int(c) for c in isbn]
    return sum(d * (10 - i) for i, d in enumerate(digits)) % 11 == 0


def _is_isbn13(isbn):
    if len(isbn) != 13 or not isbn.isdecimal():
        return False
    if not isbn.startswith(("978", "979")):
        return False
    return sum(int(c) * (3 if i % 2 else 1)
               for i, c in enumerate(isbn)) % 10 == 0


# ------------------------------------------------------- publication year
GREGORIAN = "gregorian"
JALALI = "jalali"
CALENDARS = (GREGORIAN, JALALI)
# A Jalali year starts in March, so it is mapped to the Gregorian year in
# which it starts (1400 -> 2021).
JALALI_OFFSET = 621
MIN_YEAR = 1000   # Gregorian


def to_gregorian_year(year, calendar):
    if year is None or calendar not in CALENDARS:
        return None
    return year + JALALI_OFFSET if calendar == JALALI else year


def year_range(calendar):
    """Allowed (lowest, highest) year in the given calendar."""
    offset = JALALI_OFFSET if calendar == JALALI else 0
    return MIN_YEAR - offset, timezone.now().year - offset


# ------------------------------------------------------------ cover image
MAX_COVER_BYTES = 2 * 1024 * 1024
MAX_COVER_SIDE = 4000   # pixels
COVER_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


def validate_cover(upload):
    """Checks the real content of the file (not its name) and gives it a
    random name."""
    if upload.size > MAX_COVER_BYTES:
        raise ValidationError("The cover image must be at most 2 MB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(upload) as image:
                image_format, size = image.format, image.size
                image.verify()
    except Exception:
        raise ValidationError("The file is not a valid image.") from None
    if image_format not in COVER_FORMATS:
        raise ValidationError("Allowed image types: JPEG, PNG, WEBP.")
    if max(size) > MAX_COVER_SIDE:
        raise ValidationError(
            f"The image must be at most {MAX_COVER_SIDE} pixels per side.")
    upload.seek(0)
    upload.name = f"{uuid.uuid4().hex}.{COVER_FORMATS[image_format]}"
    return upload


def cover_storage():
    """Covers are kept outside any public folder; only the cover APIs
    (which check permissions) read them."""
    return FileSystemStorage(location=settings.BASE_DIR / "private_media")