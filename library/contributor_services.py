"""Author and publisher rules: requests and review (AP-06, AP-07)."""
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from .search import normalize_text

DUPLICATE = {"name": ["This name already exists."]}


def submit_contributor(model, user, name):
    """
    A librarian's request is pending; an admin's is approved at once.
    A rejected item with the same name is opened again.
    """
    norm = normalize_text(name)
    if not norm:
        raise ValidationError({"name": ["A name is required."]})
    item = model.objects.filter(name_norm=norm[:200]).first()
    if item and item.status != model.Status.REJECTED:
        raise ValidationError(DUPLICATE)
    item = item or model()
    approved = user.is_admin()
    item.name = " ".join(name.split())
    item.status = (model.Status.APPROVED if approved
                   else model.Status.PENDING)
    item.requested_by = None if approved else user
    item.reviewed_by = user if approved else None
    item.reviewed_at = timezone.now() if approved else None
    item.rejection_reason = ""
    try:
        with transaction.atomic():
            item.save()
    except IntegrityError:
        raise ValidationError(DUPLICATE) from None
    return item


@transaction.atomic
def review_contributor(item, user, approve, reason=""):
    """Only a pending request can be approved or rejected."""
    model = type(item)
    item = model.objects.select_for_update().get(pk=item.pk)
    if item.status != model.Status.PENDING:
        raise ValidationError(
            {"status": ["Only a pending request can be reviewed."]})
    item.status = (model.Status.APPROVED if approve
                   else model.Status.REJECTED)
    item.rejection_reason = "" if approve else reason
    item.reviewed_by = user
    item.reviewed_at = timezone.now()
    item.save()
    return item
