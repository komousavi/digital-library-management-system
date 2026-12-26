"""
Turns URL parameters (?search=...&category=1,2&ordering=title) into a
queryset. Used by the resource list; Advanced Search is the same endpoint
with more parameters. Every problem is collected and returned as ONE
400 response so the app can show all of them at once.
"""
from django.db.models import F
from rest_framework.exceptions import ValidationError

from .category_services import resource_ids_in
from .book_fields import CALENDARS, to_gregorian_year
from .models import Resource
from .search import filter_by_text, persian_sort_key

MAX_TEXT_LENGTH = 100

# URL parameter -> normalised Resource column it searches (see library/search.py)
TEXT_PARAMS = {
    "search": "title_norm",        # basic search (title only)
    "title": "title_norm",         # advanced search fields
    "author": "authors_norm",
    "publisher": "publisher__name_norm",
    "keywords": "keywords_norm",
    "description": "description_norm",
}
ORDERINGS = ("newest", "oldest", "title", "-title", "year", "-year")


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


def _year_filter(queryset, params, errors):
    """?year_from=1390&year_to=1400&calendar=jalali"""
    names = [n for n in ("year_from", "year_to") if params.get(n) is not None]
    if not names:
        return queryset
    calendar = params.get("calendar", "").lower()
    if calendar not in CALENDARS:
        errors["calendar"] = f"Required with a year: {', '.join(CALENDARS)}."
        return queryset
    years = {}
    for name in names:
        raw = params[name].strip()
        if raw.isdecimal() and len(raw) <= 4:
            years[name] = to_gregorian_year(int(raw), calendar)
        else:
            errors[name] = "Must be a year."
    if len(years) == 2 and years["year_from"] > years["year_to"]:
        errors["year_to"] = "Must not be before year_from."
    if "year_from" in years:
        queryset = queryset.filter(
            publication_year_gregorian__gte=years["year_from"])
    if "year_to" in years:
        queryset = queryset.filter(
            publication_year_gregorian__lte=years["year_to"])
    return queryset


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
        if not ids or not all(
                i.isascii() and i.isdigit() and len(i) <= 18 for i in ids):
            errors["category"] = ("Category must be a number "
                                  "(or a comma separated list of numbers).")
        else:
            queryset = queryset.filter(
                pk__in=resource_ids_in([int(i) for i in ids]))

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

    queryset = _year_filter(queryset, params, errors)

    ordering = params.get("ordering", "newest")
    if ordering not in ORDERINGS:
        errors["ordering"] = f"Allowed values: {', '.join(ORDERINGS)}."

    if errors:
        raise ValidationError(errors)

    if ordering == "newest":
        return queryset.order_by("-created_at", "-id")
    if ordering == "oldest":
        return queryset.order_by("created_at", "id")
    if ordering in ("year", "-year"):
        year = F("publication_year_gregorian")
        year = year.desc(nulls_last=True) if ordering == "-year" \
            else year.asc(nulls_last=True)
        return queryset.order_by(year, "-id")
    # Title order is done in Python so Persian letters sort correctly.
    rows = list(queryset)
    rows.sort(key=lambda r: (persian_sort_key(r.title), r.id),
              reverse=(ordering == "-title"))
    return rows