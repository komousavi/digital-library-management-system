"""Small helpers shared by the test files."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from access.models import ResearcherAccess, Subscription, SubscriptionPlan
from library.models import Resource

User = get_user_model()


def make(title, **kw):
    kw.setdefault("status", Resource.Status.PUBLISHED)
    kw.setdefault("access_type", Resource.AccessType.PUBLIC)
    category = kw.pop("category", None)
    resource = Resource.objects.create(title=title, **kw)
    if category:
        resource.categories.add(category)
    return resource


def titles(items):
    return [i["title"] for i in items]


def make_user(name="ali"):
    return User.objects.create_user(name)   # no password: tests use force_authenticate (fast)


def make_plan(name="basic", **kw):
    kw.setdefault("duration_days", 30)
    kw.setdefault("covers_all_resources", True)
    return SubscriptionPlan.objects.create(name=name, **kw)


def subscribe(user, plan, **kw):
    kw.setdefault("status", Subscription.Status.ACTIVE)
    return Subscription.objects.create(user=user, plan=plan, **kw)


def make_researcher(user, days=30, **kw):
    return ResearcherAccess.objects.create(
        user=user, end_date=timezone.now() + timedelta(days=days), **kw)
