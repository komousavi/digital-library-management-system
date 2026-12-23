"""Business rules of the librarian panel (no HTTP code lives here)."""
from django.db import transaction
from django.db.models import Count, Q
from rest_framework.exceptions import ValidationError

from .models import Category, Resource
from .search import persian_sort_key

MAX_TEXT_LENGTH = 100
SEARCH_FIELDS = ("title", "authors", "keywords")
ORDERINGS = ("newest", "oldest", "title", "-title")

# File-processing status shown in the panel (LB-13). There is no file upload
# yet, so a resource either has no file format recorded or has one
# registered. The real processing states (pending, processing, ready,
# failed) arrive with the upload feature and only change file_status().
FILE_NONE = "no_file"
FILE_REGISTERED = "registered"
FILE_STATUSES = (FILE_NONE, FILE_REGISTERED)

# Fields a published resource must always have (LB-07, LB-10).
PUBLISHED_REQUIRED = ("title", "category", "language", "file_type")


# ------------------------------------------------------------------ scope
def manageable_resources(user):
    """LB-04: every librarian (and admin) manages ALL resources, whatever
    their status, visibility or access type. `user` is a parameter so the
    scope can be narrowed later without changing the views."""
    return Resource.objects.select_related("category").all()


def file_status(resource):
    """LB-13: file-processing status of a resource."""
    return FILE_REGISTERED if resource.file_type else FILE_NONE


# ------------------------------------------------- publication life cycle
def cleared_published_fields(resource, changes):
    """LB-07: returns {field: message} for every required field that
    `changes` would empty on a published resource. A field that is already
    empty is not a problem, so old data can still be edited. Drafts and
    archived resources may change freely."""
    if resource.status != Resource.Status.PUBLISHED:
        return {}
    problems = {}
    for field in PUBLISHED_REQUIRED:
        if field in changes and not changes[field] and getattr(resource, field):
            label = field.replace("_", " ")
            problems[field] = f"A published resource must keep its {label}."
    return problems


def publication_problems(resource):
    """LB-09 / LB-10: {field: message} for what is still missing before the
    resource can be published. Empty means it is ready."""
    return {
        field: f"A {field.replace('_', ' ')} is required to publish."
        for field in PUBLISHED_REQUIRED
        if not getattr(resource, field)
    }


@transaction.atomic
def publish_resource(resource):
    """LB-10: make a draft or archived resource visible to readers.
    Refused with the missing fields while it is incomplete. Publishing a
    published resource changes nothing, so a double click is harmless."""
    resource = Resource.objects.select_for_update().get(pk=resource.pk)
    if resource.status == Resource.Status.PUBLISHED:
        return resource
    problems = publication_problems(resource)
    if problems:
        raise ValidationError(problems)
    resource.status = Resource.Status.PUBLISHED
    resource.save(update_fields=["status"])
    return resource


@transaction.atomic
def archive_resource(resource):
    """LB-11: take a resource away from readers without deleting anything.
    It can be published again later. Archiving twice changes nothing."""
    resource = Resource.objects.select_for_update().get(pk=resource.pk)
    if resource.status != Resource.Status.ARCHIVED:
        resource.status = Resource.Status.ARCHIVED
        resource.save(update_fields=["status"])
    return resource


def attach_category(resource, category):
    """LB-08: put the resource in a category (one per resource). `None`
    removes it, which a published resource does not allow."""
    problems = cleared_published_fields(resource, {"category": category})
    if problems:
        raise ValidationError(problems)
    resource.category = category
    resource.save(update_fields=["category"])
    return resource


# ------------------------------------------------------------- categories
def _spellings(word):
    """The spellings of a word that may be stored in the database.
    Persian ی/ک and Arabic ي/ك look the same but are different letters."""
    persian = word.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک")
    arabic = persian.replace("ی", "ي").replace("ک", "ك")
    return {word, persian, arabic}


def categories_with_counts():
    """All categories with the number of resources in each one."""
    return Category.objects.annotate(resource_count=Count("resources"))


def category_name_taken(name, exclude_pk=None):
    """True when another category already has this name, ignoring letter
    case and the Persian/Arabic spelling of ی and ک."""
    match = Q()
    for spelling in _spellings(name):
        match |= Q(name__iexact=spelling)
    return Category.objects.filter(match).exclude(pk=exclude_pk).exists()


@transaction.atomic
def delete_category(category):
    """Deletes an EMPTY category. A category that still has resources is
    refused, because the database would silently remove the category from
    those resources, even from published ones that must keep it."""
    category = Category.objects.select_for_update().get(pk=category.pk)
    count = category.resources.count()
    if count:
        raise ValidationError({
            "category": f"This category still has {count} resource(s). "
                        "Move them to another category first."})
    category.delete()


# ------------------------------------------------------- list: search/filter
def _split(value):
    return [v.strip() for v in value.split(",") if v.strip()]


def _search(queryset, errors, raw):
    """?search=words - every word must appear in the title, the authors or
    the keywords. The half-space (ZWNJ) counts as a space."""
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
    if not values or any(v not in allowed for v in values):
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