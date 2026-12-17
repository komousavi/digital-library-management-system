"""
Detection and management of subscriptions / researcher access.

Everything here judges status AND dates at the moment of the call, so a
cancelled or expired entitlement stops working immediately.
"""
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import ResearcherAccess, Subscription


def is_real_user(user):
    """Logged in AND account enabled (account status check, AC-13)."""
    return bool(user is not None and user.is_authenticated and user.is_active)


# ---------------------------------------------------------------- detection
def active_subscriptions(user, now=None):
    now = now or timezone.now()
    if not is_real_user(user):
        return Subscription.objects.none()
    return Subscription.objects.filter(
        user=user, status=Subscription.Status.ACTIVE,
        start_date__lte=now, end_date__gt=now,
        plan__is_active=True,
    ).select_related("plan")


def has_active_subscription(user, now=None):
    return active_subscriptions(user, now).exists()


def subscription_allows(user, resource, operation, now=None):
    """operation is "read" or "download". Does an active subscription
    cover this resource AND include that feature?"""
    for sub in active_subscriptions(user, now):
        plan = sub.plan
        feature = plan.can_read if operation == "read" else plan.can_download
        if feature and plan.covers(resource):
            return True
    return False


def has_researcher_access(user, now=None):
    now = now or timezone.now()
    if not is_real_user(user):
        return False
    return ResearcherAccess.objects.filter(
        user=user, status=ResearcherAccess.Status.ACTIVE,
        start_date__lte=now, end_date__gt=now,
    ).exists()


# --------------------------------------------------------------- management
def renew_subscription(subscription, now=None):
    """Policy: a still-running subscription is extended from its end date;
    an expired or cancelled one is replaced by a NEW subscription that starts
    now (history is kept). Returns the subscription that is now valid."""
    now = now or timezone.now()
    if not subscription.plan.is_active:
        raise ValidationError("This plan is no longer active.")
    if subscription.status == Subscription.Status.ACTIVE \
            and subscription.end_date > now:
        subscription.end_date += timedelta(days=subscription.plan.duration_days)
        subscription.save()
        return subscription
    return Subscription.objects.create(
        user=subscription.user, plan=subscription.plan,
        start_date=now, status=Subscription.Status.ACTIVE)


def cancel_subscription(subscription, now=None):
    """Effective immediately: the status check happens on every request."""
    now = now or timezone.now()
    if subscription.status in (Subscription.Status.PENDING,
                               Subscription.Status.ACTIVE):
        subscription.status = Subscription.Status.CANCELLED
        subscription.cancelled_at = now
        subscription.save()
    return subscription


def revoke_researcher_access(access, now=None):
    now = now or timezone.now()
    if access.status == ResearcherAccess.Status.ACTIVE:
        access.status = ResearcherAccess.Status.REVOKED
        access.revoked_at = now
        access.save()
    return access


def renew_researcher_access(access, days, now=None):
    """Extend a running access, or restart an ended one from today."""
    now = now or timezone.now()
    if access.status == ResearcherAccess.Status.REVOKED:
        raise ValidationError("A revoked access cannot be renewed. "
                              "Grant a new one instead.")
    base = access.end_date if access.end_date > now else now
    if base == now:
        access.start_date = now
    access.end_date = base + timedelta(days=days)
    access.status = ResearcherAccess.Status.ACTIVE
    access.save()
    return access


def expire_entitlements(now=None):
    """Mark finished entitlements as EXPIRED (for tidy admin lists). Access
    checks never depend on this running - they look at the dates."""
    now = now or timezone.now()
    subs = Subscription.objects.filter(
        status=Subscription.Status.ACTIVE, end_date__lte=now
    ).update(status=Subscription.Status.EXPIRED)
    res = ResearcherAccess.objects.filter(
        status=ResearcherAccess.Status.ACTIVE, end_date__lte=now
    ).update(status=ResearcherAccess.Status.EXPIRED)
    return subs, res
