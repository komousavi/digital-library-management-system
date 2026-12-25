"""Rules for edit and delete requests (CR-01 to CR-06)."""
from django.db import IntegrityError, transaction
from django.db.models import OuterRef, Subquery
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .category_services import category_name_taken
from .models import Author, Category, ChangeRequest, Publisher
from .search import normalize_text

MODELS = {"category": Category, "author": Author, "publisher": Publisher}


def with_pending_change(queryset, target):
    """Adds "edit", "delete" or None to every item (for the Pending badge)."""
    pending = ChangeRequest.objects.filter(
        target=target, target_id=OuterRef("pk"),
        status=ChangeRequest.Status.PENDING)
    return queryset.annotate(
        pending_change=Subquery(pending.values("type")[:1]))


def _fail(field, message):
    raise ValidationError({field: [message]})


def _find(target, pk):
    item = MODELS[target].objects.select_for_update().filter(pk=pk).first()
    if item is None:
        _fail("target_id", "This item does not exist.")
    return item


def _check_name(target, name, item):
    if target == "category":
        taken = category_name_taken(name, exclude_pk=item.pk)
    else:
        taken = MODELS[target].objects.filter(
            name_norm=normalize_text(name)[:200]).exclude(pk=item.pk).exists()
    if taken:
        _fail("name", "This name already exists.")


def _check_unused(target, item):
    """CR-05: an item with books cannot be deleted, not even by an admin."""
    count = item.resources.count()
    if count:
        _fail(target, f"This {target} is used by {count} book(s) "
                      "and cannot be deleted.")


@transaction.atomic
def submit_change(user, data):
    target, kind = data["target"], data["type"]
    item = _find(target, data["target_id"])
    if item.status != item.Status.APPROVED:
        _fail("target_id", "Only approved items can be changed.")

    name = " ".join(data.get("name", "").split())
    color = data.get("color", "").upper()
    if color and target != "category":
        _fail("color", "Only a category has a color.")

    if kind == ChangeRequest.Type.DELETE:
        _check_unused(target, item)
        name = color = ""
    else:
        if name == item.name:
            name = ""
        if color == getattr(item, "color", ""):
            color = ""
        if not name and not color:
            _fail("name", "Send a new value.")
        if name:
            _check_name(target, name, item)
            if target == "category" and len(name) > 120:
                _fail("name", "At most 120 characters.")

    try:
        with transaction.atomic():
            return ChangeRequest.objects.create(
                type=kind, target=target, target_id=item.pk,
                old_name=item.name, old_color=getattr(item, "color", ""),
                new_name=name, new_color=color, requested_by=user)
    except IntegrityError:
        _fail("target_id", "This item already has a pending request.")


def close_requests(target, pk, user):
    """Rejects pending requests of an item that no longer exists."""
    ChangeRequest.objects.filter(
        target=target, target_id=pk, status=ChangeRequest.Status.PENDING,
    ).update(status=ChangeRequest.Status.REJECTED, reviewed_by=user,
             reviewed_at=timezone.now(),
             rejection_reason="The item was deleted.")


@transaction.atomic
def delete_item(target, item, user):
    """Direct delete by an admin."""
    item = _find(target, item.pk)
    _check_unused(target, item)
    pk = item.pk
    item.delete()
    close_requests(target, pk, user)


@transaction.atomic
def rename_item(target, item, name):
    """Direct edit of an author or publisher by an admin."""
    item = _find(target, item.pk)
    name = " ".join(name.split())
    if not name:
        _fail("name", "A name is required.")
    _check_name(target, name, item)
    item.name = name
    item.save()
    return item


@transaction.atomic
def review_change(change, user, approve, reason=""):
    """CR-06: only a pending request can be reviewed."""
    change = ChangeRequest.objects.select_for_update().get(pk=change.pk)
    if change.status != ChangeRequest.Status.PENDING:
        _fail("status", "Only a pending request can be reviewed.")

    change.status = (ChangeRequest.Status.APPROVED if approve
                     else ChangeRequest.Status.REJECTED)
    change.rejection_reason = "" if approve else reason
    change.reviewed_by = user
    change.reviewed_at = timezone.now()
    change.save()

    if approve:
        item = _find(change.target, change.target_id)
        if change.type == ChangeRequest.Type.DELETE:
            _check_unused(change.target, item)
            item.delete()
        else:
            if change.new_name:
                _check_name(change.target, change.new_name, item)
                item.name = change.new_name
            if change.new_color:
                item.color = change.new_color
            item.save()
    return change
