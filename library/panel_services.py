"""Business rules of the librarian panel (no HTTP code lives here)."""

from django.db import transaction
from django.db.models import Count, OuterRef, Prefetch, Q, Subquery
from rest_framework.exceptions import ValidationError

from .category_services import resource_ids_in
from .change_services import with_pending_change
from .models import Category, Resource, ResourceFile
from .search import persian_sort_key


MAX_TEXT_LENGTH = 100

SEARCH_FIELDS = ("title", "authors", "keywords", "publisher__name")

ORDERINGS = ("newest", "oldest", "title", "-title")


# File-processing status shown in the panel. "registered" means that a
# file format was entered but no file has been uploaded yet.
FILE_NONE = "no_file"
FILE_REGISTERED = "registered"

FILE_STATUSES = (FILE_NONE, FILE_REGISTERED, *ResourceFile.Status.values)


# All fields required before publishing a resource.
PUBLISHED_REQUIRED = (
    "title",
    "category",
    "language",
    "file_type",
    "access_type",
)


# ------------------------------------------------------------------
# Resource scope
# ------------------------------------------------------------------

def manageable_resources(user):
    """
    Every librarian and admin can manage all resources,
    regardless of their status, visibility or access type.
    """
    versions = ResourceFile.objects.defer("extracted_text")
    return Resource.objects.select_related("publisher").prefetch_related(
        "categories", "author_list", Prefetch("files", queryset=versions))


def file_status(resource):
    """
    Processing status of the newest uploaded version.
    """
    versions = resource.files.all()

    if versions:
        return versions[0].status

    return FILE_REGISTERED if resource.file_type else FILE_NONE


# ------------------------------------------------------------------
# Publication life cycle
# ------------------------------------------------------------------

def cleared_published_fields(resource, changes):
    """
    Prevents required fields from being cleared on published resources.

    Drafts and archived resources may be edited freely.
    """

    if resource.status != Resource.Status.PUBLISHED:
        return {}

    problems = {}

    for field in PUBLISHED_REQUIRED:
        if (
            field in changes
            and not changes[field]
            and getattr(resource, field)
        ):
            label = field.replace("_", " ")

            problems[field] = (
                f"A published resource must keep its {label}."
            )

    return problems


def publication_problems(resource):
    """
    Returns the fields that are missing before publication.
    """

    problems = {
        field: (
            f"A {field.replace('_', ' ')} is required to publish."
        )
        for field in PUBLISHED_REQUIRED
        if not getattr(resource, field)
    }

    ready = any(
        version.status == ResourceFile.Status.SUCCEEDED
        for version in resource.files.all()
    )

    if resource.file_type and not ready:
        problems["file"] = (
            "A successfully processed file is required to publish."
        )

    return problems


@transaction.atomic
def publish_resource(resource):
    """
    Publishes a draft or archived resource.

    Publication is refused if any required field is missing.
    """

    resource = (
        Resource.objects
        .select_for_update()
        .get(pk=resource.pk)
    )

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
    """
    Archives a resource without deleting it.
    """

    resource = (
        Resource.objects
        .select_for_update()
        .get(pk=resource.pk)
    )

    if resource.status != Resource.Status.ARCHIVED:
        resource.status = Resource.Status.ARCHIVED

        resource.save(update_fields=["status"])

    return resource


def attach_category(resource, categories):
    """
    Replaces the categories of a resource (an empty list removes them).
    """

    problems = cleared_published_fields(
        resource,
        {"category": categories[0] if categories else None},
    )

    if problems:
        raise ValidationError(problems)

    resource.categories.set(categories)

    return resource


# ------------------------------------------------------------------
# Category management
# ------------------------------------------------------------------

def _spellings(word):
    """
    Handles Persian and Arabic character variations.
    """

    persian = (
        word
        .replace("ي", "ی")
        .replace("ى", "ی")
        .replace("ك", "ک")
    )

    arabic = (
        persian
        .replace("ی", "ي")
        .replace("ک", "ك")
    )

    return {word, persian, arabic}


def categories_with_counts(user):
    """
    Categories with their resource counts. An admin sees all of them;
    a librarian sees approved ones and his or her own requests.
    """

    queryset = with_pending_change(
        Category.objects.annotate(resource_count=Count("resources")),
        "category",
    ).order_by("name")

    if user.is_admin():
        return queryset

    return queryset.filter(
        Q(status=Category.Status.APPROVED) | Q(requested_by=user)
    )


@transaction.atomic
def delete_category(category):
    """
    Deletes an empty category.

    A category containing resources cannot be deleted.
    """

    category = (
        Category.objects
        .select_for_update()
        .get(pk=category.pk)
    )

    count = category.resources.count()

    if count:
        raise ValidationError({
            "category": (
                f"This category still has {count} resource(s). "
                "Move them to another category first."
            )
        })

    category.delete()


# ------------------------------------------------------------------
# Resource list, search and filters
# ------------------------------------------------------------------

def _split(value):
    return [
        item.strip()
        for item in value.split(",")
        if item.strip()
    ]


def _search(queryset, errors, raw):
    """
    Searches title, authors and keywords.
    """

    text = raw.strip()

    if len(text) > MAX_TEXT_LENGTH:
        errors["search"] = (
            f"At most {MAX_TEXT_LENGTH} characters."
        )

        return queryset

    for word in text.replace("\u200c", " ").lower().split():

        match = Q()

        for spelling in _spellings(word):

            for field in SEARCH_FIELDS:

                match |= Q(
                    **{f"{field}__icontains": spelling}
                )

        queryset = queryset.filter(match)

    return queryset


def _choice_filter(
    queryset,
    params,
    errors,
    name,
    field,
    allowed,
):
    raw = params.get(name)

    if raw is None:
        return queryset

    values = [
        value.lower()
        for value in _split(raw)
    ]

    if not values or any(
        value not in allowed
        for value in values
    ):
        errors[name] = (
            f"Allowed values: {', '.join(allowed)}."
        )

        return queryset

    return queryset.filter(
        **{f"{field}__in": values}
    )


def _file_status_filter(queryset, params, errors):
    raw = params.get("file_status")

    if raw is None:
        return queryset

    values = [
        value.lower()
        for value in _split(raw)
    ]

    if not values or any(
        value not in FILE_STATUSES
        for value in values
    ):
        errors["file_status"] = (
            f"Allowed values: {', '.join(FILE_STATUSES)}."
        )

        return queryset

    newest = ResourceFile.objects.filter(
        resource=OuterRef("pk")
    ).order_by("-version")

    queryset = queryset.annotate(
        latest_status=Subquery(newest.values("status")[:1])
    )

    match = Q(latest_status__in=values)

    if FILE_NONE in values:
        match |= Q(latest_status__isnull=True, file_type="")

    if FILE_REGISTERED in values:
        match |= Q(latest_status__isnull=True) & ~Q(file_type="")

    return queryset.filter(match)


def build_panel_queryset(base, params):
    """
    Applies search, filters and ordering to the resource list.
    """

    errors = {}
    queryset = base

    if params.get("search") is not None:
        queryset = _search(
            queryset,
            errors,
            params["search"],
        )

    queryset = _choice_filter(
        queryset,
        params,
        errors,
        "status",
        "status",
        Resource.Status.values,
    )

    queryset = _choice_filter(
        queryset,
        params,
        errors,
        "file_type",
        "file_type",
        Resource.FileType.values,
    )

    queryset = _choice_filter(
        queryset,
        params,
        errors,
        "access_type",
        "access_type",
        Resource.AccessType.values,
    )

    queryset = _choice_filter(
        queryset,
        params,
        errors,
        "visibility",
        "visibility",
        Resource.Visibility.values,
    )

    queryset = _file_status_filter(
        queryset,
        params,
        errors,
    )

    category = params.get("category")

    if category is not None:

        ids = _split(category)

        if not ids or not all(
            item.isascii() and item.isdigit() and len(item) <= 18
            for item in ids
        ):
            errors["category"] = (
                "Category must be a number "
                "(or a comma separated list of numbers)."
            )

        else:
            queryset = queryset.filter(
                pk__in=resource_ids_in([int(item) for item in ids])
            )

    language = params.get("language")

    if language is not None:

        values = _split(language)

        if not values:
            errors["language"] = (
                "Language must not be empty."
            )

        else:
            queryset = queryset.filter(
                language__in=[
                    value.lower()
                    for value in values
                ]
            )

    featured = params.get("is_featured")

    if featured is not None:

        if featured.lower() in ("true", "1"):

            queryset = queryset.filter(
                is_featured=True
            )

        elif featured.lower() in ("false", "0"):

            queryset = queryset.filter(
                is_featured=False
            )

        else:
            errors["is_featured"] = (
                "Allowed values: true, false."
            )

    ordering = params.get("ordering", "newest")

    if ordering not in ORDERINGS:
        errors["ordering"] = (
            f"Allowed values: {', '.join(ORDERINGS)}."
        )

    if errors:
        raise ValidationError(errors)

    if ordering == "newest":
        return queryset.order_by(
            "-created_at",
            "-id",
        )

    if ordering == "oldest":
        return queryset.order_by(
            "created_at",
            "id",
        )

    # Persian title ordering is handled in Python.
    rows = list(queryset)

    rows.sort(
        key=lambda resource: (
            persian_sort_key(resource.title),
            resource.id,
        ),
        reverse=(ordering == "-title"),
    )

    return rows