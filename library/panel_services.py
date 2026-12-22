"""Business rules of the librarian panel."""
from django.db.models import Q
from rest_framework.exceptions import ValidationError

from .models import Resource
from .search import persian_sort_key

MAX_TEXT_LENGTH = 100
SEARCH_FIELDS = ("title", "authors", "keywords")
ORDERINGS = ("newest", "oldest", "title", "-title")

# LB-13: file-processing status. The system has no file upload yet, so for
# now a resource either has no file format recorded or has one registered.
# The real processing states (pending, processing, ready, failed) arrive
# with the file upload feature and will only change file_status() below.
FILE_NONE = "no_file"
FILE_REGISTERED = "registered"
FILE_STATUSES = (FILE_NONE, FILE_REGISTERED)


# LB-07 / LB-10: what a published resource must always keep. The publish
# action itself (step 6) uses the same list.
PUBLISHED_REQUIRED = ("title", "category", "language", "file_type")


def manageable_resources(user):
    """LB-04: the resources a librarian (or admin) may manage in the panel.

    Decision: every librarian manages ALL resources, whatever their status
    (draft, published, archived), visibility or access type. Nothing is
    hidden here, unlike access_control.visible_resources(), which is only
    for readers. `user` is kept as a parameter so the scope can be narrowed
    later (for example "only my own resources") without changing the views.
    """
    return Resource.objects.select_related("category").all()


def file_status(resource):
    """LB-13: the file-processing status shown next to the publication
    status (`status`) in the panel."""
    return FILE_REGISTERED if resource.file_type else FILE_NONE


def cleared_published_fields(resource, changes):
    """LB-07: a published resource must not lose information it already
    has. Returns {field: message} for every required field that the
    `changes` would empty (an empty field that is already empty is not a
    problem, so old data can still be edited). Drafts and archived
    resources may change freely."""
    if resource.status != Resource.Status.PUBLISHED:
        return {}
    problems = {}
    for field in PUBLISHED_REQUIRED:
        if field in changes and not changes[field] and getattr(resource, field):
            label = field.replace("_", " ")
            problems[field] = f"A published resource must keep its {label}."
    return problems


def attach_category(resource, category):
    """LB-08: put the resource in a category (one category per resource).
    `category=None` removes it, which a published resource does not allow."""
    problems = cleared_published_fields(resource, {"category": category})
    if problems:
        raise ValidationError(problems)
    resource.category = category
    resource.save(update_fields=["category"])
    return resource


# ------------------------------------------------------- list: search/filter
def _split(value):
    return [v.strip() for v in value.split(",") if v.strip()]


def _spellings(word):
    """The spellings of one word that may be stored in the database.
    Persian ی/ک and Arabic ي/ك look the same but are different letters, so
    a librarian typing one form must still find the other."""
    persian = word.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک")
    arabic = persian.replace("ی", "ي").replace("ک", "ك")
    return {word, persian, arabic}


def _search(queryset, errors, raw):
    """?search=words - every word must appear in the title, the authors or
    the keywords. The half-space (ZWNJ) counts as a space, so "نرم افزار"
    finds "نرم‌افزار"."""
    text = raw.strip()
    if len(text) > MAX_TEXT_LENGTH:
        errors["search"] = f"At most {MAX_TEXT_LENGTH} characters."
        return queryset
    for word in text.replace("\u200c", " ").lower().split():
        match = Q()
        for spelling in _spellings(word):
            for field in SEARCH_FIELDS:
                match |= Q(**{f"{field}__icontains": spelling})
        queryset = queryset.filter(match)
    return queryset


def _choice_filter(queryset, params, errors, name, field, allowed):
    raw = params.get(name)
    if raw is None:
        return queryset
    values = [v.lower() for v in _split(raw)]
    bad = [v for v in values if v not in allowed]
    if not values or bad:
        errors[name] = f"Allowed values: {', '.join(allowed)}."
        return queryset
    return queryset.filter(**{f"{field}__in": values})   # several = OR


def _file_status_filter(queryset, params, errors):
    raw = params.get("file_status")
    if raw is None:
        return queryset
    values = [v.lower() for v in _split(raw)]
    if not values or any(v not in FILE_STATUSES for v in values):
        errors["file_status"] = f"Allowed values: {', '.join(FILE_STATUSES)}."
        return queryset
    match = Q()
    if FILE_NONE in values:
        match |= Q(file_type="")
    if FILE_REGISTERED in values:
        match |= ~Q(file_type="")
    return queryset.filter(match)


def build_panel_queryset(base, params):
    """Turns URL parameters into the panel resource list. Different
    parameters are combined with AND, several values inside one parameter
    (status=draft,archived) with OR. Every problem is collected and returned
    as ONE 400 response, like the public list does."""
    errors, queryset = {}, base

    if params.get("search") is not None:
        queryset = _search(queryset, errors, params["search"])

    queryset = _choice_filter(queryset, params, errors, "status", "status",
                              Resource.Status.values)
    queryset = _choice_filter(queryset, params, errors, "file_type",
                              "file_type", Resource.FileType.values)
    queryset = _choice_filter(queryset, params, errors, "access_type",
                              "access_type", Resource.AccessType.values)
    queryset = _choice_filter(queryset, params, errors, "visibility",
                              "visibility", Resource.Visibility.values)
    queryset = _file_status_filter(queryset, params, errors)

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

    featured = params.get("is_featured")
    if featured is not None:
        if featured.lower() in ("true", "1"):
            queryset = queryset.filter(is_featured=True)
        elif featured.lower() in ("false", "0"):
            queryset = queryset.filter(is_featured=False)
        else:
            errors["is_featured"] = "Allowed values: true, false."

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