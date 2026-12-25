"""Category rules: selection, names, requests and review (CAT-02 to CAT-07)."""
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .models import Category, Resource


def approved_categories():
    """CAT-12: only these can be selected for a book."""
    return Category.objects.filter(status=Category.Status.APPROVED)


def resource_ids_in(category_ids):
    """Sub query for the ?category= filter (no duplicate rows)."""
    return Resource.categories.through.objects.filter(
        category_id__in=category_ids).values("resource_id")


def _name_match(name):
    """Ignores letter case and the Persian/Arabic forms of two letters."""
    persian = name.replace("ي", "ی").replace("ى", "ی").replace("ك", "ک")
    arabic = persian.replace("ی", "ي").replace("ک", "ك")
    match = Q()
    for spelling in {name, persian, arabic}:
        match |= Q(name__iexact=spelling)
    return match


def category_name_taken(name, exclude_pk=None, ignore_rejected=False):
    others = Category.objects.filter(_name_match(name)).exclude(pk=exclude_pk)
    if ignore_rejected:
        others = others.exclude(status=Category.Status.REJECTED)
    return others.exists()


def submit_category(user, data, approved):
    """
    Creates an approved category (admin) or a pending request (librarian).
    A rejected category with the same name is opened again.
    """
    category = Category.objects.filter(
        _name_match(data["name"]),
        status=Category.Status.REJECTED).first() or Category()
    for field, value in data.items():
        setattr(category, field, value)
    category.status = (Category.Status.APPROVED if approved
                       else Category.Status.PENDING)
    category.requested_by = None if approved else user
    category.reviewed_by = user if approved else None
    category.reviewed_at = timezone.now() if approved else None
    category.rejection_reason = ""
    try:
        with transaction.atomic():
            category.save()
    except IntegrityError:
        raise ValidationError(
            {"name": ["A category with this name already exists."]}) from None
    return category


@transaction.atomic
def review_category(category, user, approve, reason=""):
    """CAT-07: only a pending request can be approved or rejected."""
    category = Category.objects.select_for_update().get(pk=category.pk)
    if category.status != Category.Status.PENDING:
        raise ValidationError(
            {"status": ["Only a pending request can be reviewed."]})
    category.status = (Category.Status.APPROVED if approve
                       else Category.Status.REJECTED)
    category.rejection_reason = "" if approve else reason
    category.reviewed_by = user
    category.reviewed_at = timezone.now()
    category.save()
    return category
