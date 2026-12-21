"""Business rules of the librarian panel."""
from .models import Resource


def manageable_resources(user):
    """LB-04: the resources a librarian (or admin) may manage in the panel.

    Decision: every librarian manages ALL resources, whatever their status
    (draft, published, archived), visibility or access type. Nothing is
    hidden here, unlike access_control.visible_resources(), which is only
    for readers. `user` is kept as a parameter so the scope can be narrowed
    later (for example "only my own resources") without changing the views.
    """
    return Resource.objects.select_related("category").all()