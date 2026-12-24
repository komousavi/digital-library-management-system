"""Business rules of book files: upload, replace, retry and warnings."""
from django.db import IntegrityError, transaction
from django.db.models import Q
from rest_framework.exceptions import ValidationError

from .file_processing import process_file
from .file_rules import check_book_file, checksum
from .models import Resource, ResourceFile
from .search import normalize_text


def _reject_duplicate(digest):
    """LF-09: the same content is never stored twice."""
    match = ResourceFile.objects.filter(checksum=digest).first()
    if match:
        raise ValidationError({"file": [
            f"This file already exists (resource {match.resource_id}, "
            f"version {match.version})."]})


def current_file(resource):
    """The newest version that was processed successfully."""
    return resource.files.filter(
        status=ResourceFile.Status.SUCCEEDED).first()


def _sync_file_type(resource, newest):
    good = current_file(resource)
    resource.file_type = (good or newest).file_type
    resource.save(update_fields=["file_type"])


def add_file(resource, upload, user):
    """Adds the first file or a new version. Old versions are kept (LF-15)."""
    file_type = check_book_file(upload)
    digest = checksum(upload)
    _reject_duplicate(digest)

    book_file = ResourceFile(
        file_type=file_type, checksum=digest, size=upload.size,
        original_name=upload.name[:255], uploaded_by=user)
    try:
        with transaction.atomic():
            resource = Resource.objects.select_for_update().get(pk=resource.pk)
            newest = resource.files.first()
            book_file.resource = resource
            book_file.version = newest.version + 1 if newest else 1
            book_file.file = upload
            book_file.save()
    except Exception as error:
        # Never leave a file on disk without its database record.
        if book_file.file and book_file.file._committed:
            book_file.file.delete(save=False)
        if isinstance(error, IntegrityError):
            _reject_duplicate(digest)
        raise

    process_file(book_file)
    _sync_file_type(resource, book_file)
    return book_file


def retry_processing(resource):
    """LF-14: process the newest version again if it did not succeed."""
    newest = resource.files.first()
    if newest is None:
        raise ValidationError({"file": ["This resource has no file."]})
    if newest.status == ResourceFile.Status.SUCCEEDED:
        raise ValidationError(
            {"file": ["The file was already processed successfully."]})
    process_file(newest)
    _sync_file_type(resource, newest)
    return newest


def similarity_warnings(resource):
    """LF-10: a similar title or ISBN is only a warning, never a rejection."""
    match = Q()
    title = normalize_text(resource.title)
    if title:
        match |= Q(title_norm=title)
    if resource.isbn:
        match |= Q(isbn=resource.isbn)
    if not match:
        return []
    others = Resource.objects.filter(match).exclude(pk=resource.pk)[:5]
    return [f"Resource {other.pk} has a similar title or ISBN: {other.title}"
            for other in others]
