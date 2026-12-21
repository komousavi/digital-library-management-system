"""
Persian-friendly text matching.

Persian text arrives in many spellings of the "same" word:
  ي / ك (Arabic yeh/kaf) vs ی / ک (Persian), diacritics, tatweel,
  the half-space (ZWNJ) in "نرم‌افزار" vs a normal space, آ vs ا ...
We normalise BOTH the user's query (in Python) and the stored column
(inside the database, with nested REPLACE calls) the same way, then require
every word of the query to appear. No extra columns, nothing to keep in sync.
"""
import unicodedata

from django.db.models import F, TextField, Value
from django.db.models.functions import Lower, Replace

_CHAR_MAP = {
    "ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "ؤ": "و",
    "أ": "ا", "إ": "ا", "ٱ": "ا", "آ": "ا",
    "\u200c": " ",        # half-space -> space
    "\u00a0": " ",        # no-break space -> space
    "\u0640": "",         # tatweel (kashida)
}
# Arabic diacritics: fathatan ... sukun and friends, plus dagger alif
_DIACRITICS = [chr(c) for c in range(0x064B, 0x0660)] + ["\u0670"]
_TRANSLATE = str.maketrans(
    {**_CHAR_MAP, **{ch: None for ch in _DIACRITICS}})


def normalize_text(value):
    """Python side: normalise a query (or a title) for comparison."""
    value = unicodedata.normalize("NFKC", value or "")
    value = value.translate(_TRANSLATE).lower()
    return " ".join(value.split())


def db_normalize(expression):
    """Database side: the same normalisation as an SQL expression."""
    out = TextField()   # title is a CharField, description a TextField
    for src, dst in _CHAR_MAP.items():
        expression = Replace(expression, Value(src), Value(dst),
                             output_field=out)
    for ch in _DIACRITICS:
        expression = Replace(expression, Value(ch), Value(""),
                             output_field=out)
    return Lower(expression, output_field=out)


def filter_by_text(queryset, field, raw_value, alias):
    """Keep rows whose `field` contains EVERY word of `raw_value`."""
    tokens = normalize_text(raw_value).split()
    if not tokens:
        return queryset
    queryset = queryset.annotate(**{alias: db_normalize(F(field))})
    for token in tokens:
        queryset = queryset.filter(**{f"{alias}__contains": token})
    return queryset


# ---------------------------------------------------------- Persian sorting
_ALPHABET = "ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی"
_RANK = {ch: i for i, ch in enumerate(_ALPHABET)}


def persian_sort_key(text):
    """Sorts in real Persian alphabetical order. (Plain database ordering
    uses Unicode code points, which puts پ, چ, ژ, گ in the wrong places.)
    Digits and Latin letters come first."""
    key = []
    for ch in normalize_text(text):
        if ch in _RANK:
            key.append((1, _RANK[ch]))
        elif ch.isascii():
            key.append((0, ord(ch)))
        else:
            key.append((2, ord(ch)))
    return key
