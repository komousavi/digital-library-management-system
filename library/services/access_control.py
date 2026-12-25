"""
ALL access rules live here, so views never repeat them.

Three separate questions (never mix them up):
  1. can_view_resource   - may the user SEE the book (list, details, summary)?
       -> decided by Resource.status and Resource.visibility
  2. can_read_resource   - may the user read the full content online?
  3. can_download_resource - may the user download the file?
       -> 2 and 3 are decided by Resource.access_type (+ subscription plan)
Seeing a book never implies being allowed to read or download it.
"""
from django.db.models import Exists, OuterRef, Q

from access.services import (has_researcher_access, is_real_user,
                             subscription_allows)
from library.models import Category, Resource

# Reasons sent to the app so it can pick the right button state.
REASON_LOGIN_REQUIRED = "login_required"
REASON_SUBSCRIPTION_REQUIRED = "subscription_required"
REASON_RESEARCHER_REQUIRED = "researcher_access_required"  # reserved, see notes
REASON_NOT_AVAILABLE = "not_available"


# ------------------------------------------------------------- visibility
def _visible_base(user):
    queryset = Resource.objects.filter(status=Resource.Status.PUBLISHED)
    if not has_researcher_access(user):
        queryset = queryset.filter(visibility=Resource.Visibility.PUBLIC)
    return queryset


def visible_resources(user):
    """Resources the user may SEE: published, and (if researcher-only) only
    for users with valid researcher access. access_type does NOT hide
    anything: everyone sees every public book, even if reading it needs a
    subscription."""
    return _visible_base(user).select_related(
        "publisher").prefetch_related("categories", "author_list")


def visible_categories(user):
    """Approved categories, except those that contain books but none of them
    is visible to this user (so a research-only category is not revealed)."""
    has_any = Resource.objects.filter(categories=OuterRef("pk"))
    has_visible = _visible_base(user).filter(categories=OuterRef("pk"))
    return Category.objects.filter(status=Category.Status.APPROVED).annotate(
        _has_any=Exists(has_any), _has_visible=Exists(has_visible),
    ).filter(Q(_has_any=False) | Q(_has_visible=True))


def can_view_resource(user, resource):
    if resource.status != Resource.Status.PUBLISHED:
        return False
    if resource.visibility == Resource.Visibility.RESEARCHER:
        return has_researcher_access(user)
    return True


# ---------------------------------------------------- read / download rights
def check_content_access(user, resource, operation):
    """Returns (allowed, reason). operation is "read" or "download".
    `reason` is None when allowed."""
    if not can_view_resource(user, resource):
        return False, REASON_NOT_AVAILABLE

    access_type = resource.access_type
    if access_type == Resource.AccessType.PUBLIC:
        return True, None                       # free content

    if not is_real_user(user):
        return False, REASON_LOGIN_REQUIRED     # everything else needs login
    if access_type == Resource.AccessType.REGISTERED:
        return True, None

    # SUBSCRIPTION (and the legacy RESTRICTED value, treated the same way)
    if subscription_allows(user, resource, operation):
        return True, None
    return False, REASON_SUBSCRIPTION_REQUIRED


def can_read_resource(user, resource):
    return check_content_access(user, resource, "read")[0]


def can_download_resource(user, resource):
    return check_content_access(user, resource, "download")[0]
