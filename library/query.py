"""
Turns URL parameters (?search=...&category=1,2&ordering=title) into a
queryset. Used by the resource list; Advanced Search is the same endpoint
with more parameters. Every problem is collected and returned as ONE
400 response so the app can show all of them at once.
"""
from rest_framework.exceptions import ValidationError

from .models import Resource
from .search import filter_by_text, persian_sort_key

MAX_TEXT_LENGTH = 100

# URL parameter -> normalised Resource column it searches (see library/search.py)
TEXT_PARAMS = {
    "search": "title_norm",        # basic search (title only)
    "title": "title_norm",         # advanced search fields
    "author": "authors_norm",
    "keywords": "keywords_norm",
    "description": "description_norm",
}
ORDERINGS = ("newest", "oldest", "title", "-title")


def _split(value):
    return [v.strip() for v in value.split(",") if v.strip()]


def _choice_filter(queryset, params, errors, name, field, allowed):
    raw = params.get(name)
    if raw is None:
        return queryset
    values = [v.lower() for v in _split(raw)]
    bad = [v for v in values if v not in allowed]
    if not values or bad:
        errors[name] = f"Allowed values: {', '.join(allowed)}."
        return queryset
    return queryset.filter(**{f"{field}__in": values})   # several values = OR


def build_resource_queryset(base, params):
    errors, queryset = {}, base

    for param, field in TEXT_PARAMS.items():
        raw = params.get(param)
        if raw is None:
            continue
        raw = raw.strip()
        if len(raw) > MAX_TEXT_LENGTH:
            errors[param] = f"At most {MAX_TEXT_LENGTH} characters."
            continue
        queryset = filter_by_text(queryset, field, raw)

    category = params.get("category")
    if category is not None:
        ids = _split(category)
        if not ids or not all(i.isascii() and i.isdigit() for i in ids):
            errors["category"] = ("Category must be a number "
                                  "(or a comma separated list of numbers).")
        else:
            queryset = queryset.filter(category_id__in=[int(i) for i in ids])

    language = params.get("language")
    if language is not None:
        values = _split(language)
        if not values:
            errors["language"] = "Language must not be empty."
        else:
            queryset = queryset.filter(language__in=[v.lower() for v in values])

    queryset = _choice_filter(queryset, params, errors, "file_type",
                              "file_type", Resource.FileType.values)
    queryset = _choice_filter(queryset, params, errors, "access_type",
                              "access_type", Resource.AccessType.values)

    ordering = params.get("ordering", "newest")
    if ordering not in ORDERINGS:
        errors["ordering"] = f"Allowed values: {', '.join(ORDERINGS)}."

    if errors:
        raise ValidationError(errors)

    if ordering == "newest":
        return queryset.order_by("-created_at", "-id")
    if ordering == "oldest":
        return queryset.order_by("created_at", "id")
    # Title order is done in Python so Persian letters sort correctly.
    rows = list(queryset)
    rows.sort(key=lambda r: (persian_sort_key(r.title), r.id),
              reverse=(ordering == "-title"))
    return rows
