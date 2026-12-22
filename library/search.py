"""
Persian-friendly text matching.

Persian text arrives in many spellings of the "same" word:
  ي / ك (Arabic yeh/kaf) vs ی / ک (Persian), diacritics, tatweel,
  the half-space (ZWNJ) in "نرم‌افزار" vs a normal space, آ vs ا ...

How it works: every book stores a NORMALISED copy of its searchable texts
(Resource.title_norm, authors_norm, keywords_norm, description_norm), filled
in automatically whenever the book is saved. The user's query is normalised
the same way, and a book matches when EVERY word of the query appears in the
stored copy. The database only runs a plain LIKE, so there is no deep SQL
expression for the database to choke on (an older version nested ~33 REPLACE()
calls and crashed some SQLite builds with "parser stack overflow").
"""
import unicodedata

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
    """Normalise a text (a query, or a title/author/... before it is stored)."""
    value = unicodedata.normalize("NFKC", value or "")
    value = value.translate(_TRANSLATE).lower()
    return " ".join(value.split())


def filter_by_text(queryset, norm_field, raw_value):
    """Keep rows whose normalised column `norm_field` contains EVERY word of
    `raw_value`. (`norm_field` is one of Resource.SEARCH_FIELDS' keys.)"""
    for token in normalize_text(raw_value).split():
        queryset = queryset.filter(**{f"{norm_field}__contains": token})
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
