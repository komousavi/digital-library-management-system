"""Librarian panel APIs. Every URL starts with /api/panel/."""
from rest_framework import generics

from accounts.permissions import IsLibrarianUserRole

from .panel_serializers import PanelResourceListSerializer
from .panel_services import build_panel_queryset, manageable_resources
from .views import ResourcePagination


class PanelAPIMixin:
    """LB-03: every panel view must inherit this mixin, so none of them can
    forget the role check. Only librarians and admins get through: guests
    receive 401 and ordinary members receive 403."""
    permission_classes = [IsLibrarianUserRole]


class PanelResourceListView(PanelAPIMixin, generics.ListAPIView):
    """
    GET /api/panel/resources/ - every manageable resource, 20 per page.
    Optional parameters:
      ?search=words           in the title, authors or keywords
      ?status=draft,archived  ?file_type=pdf  ?file_status=no_file
      ?access_type=public     ?visibility=researcher
      ?category=1,2  ?language=fa  ?is_featured=true
      ?ordering=newest|oldest|title|-title
      ?page=2  ?page_size=10
    Different parameters are combined with AND; several values inside one
    parameter (draft,archived) are combined with OR.
    """"""Librarian panel APIs. Every URL starts with /api/panel/."""
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsLibrarianUserRole

from .panel_serializers import (PanelCategoryAssignSerializer,
                                PanelResourceListSerializer,
                                PanelResourceSerializer)
from .panel_services import (attach_category, build_panel_queryset,
                             manageable_resources)
from .views import ResourcePagination


class PanelAPIMixin:
    """LB-03: every panel view must inherit this mixin, so none of them can
    forget the role check. Only librarians and admins get through: guests
    receive 401 and ordinary members receive 403."""
    permission_classes = [IsLibrarianUserRole]


class PanelResourceListView(PanelAPIMixin, generics.ListCreateAPIView):
    """
    GET  /api/panel/resources/ - every manageable resource, 20 per page.
    Optional parameters:
      ?search=words           in the title, authors or keywords
      ?status=draft,archived  ?file_type=pdf  ?file_status=no_file
      ?access_type=public     ?visibility=researcher
      ?category=1,2  ?language=fa  ?is_featured=true
      ?ordering=newest|oldest|title|-title
      ?page=2  ?page_size=10
    Different parameters are combined with AND; several values inside one
    parameter (draft,archived) are combined with OR.

    POST /api/panel/resources/ - LB-06: create a resource. Only the title
    is required; the new resource is always a draft (publishing is a
    separate action) and answers 201 with the whole resource.
    """
    pagination_class = ResourcePagination

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PanelResourceSerializer
        return PanelResourceListSerializer

    def get_queryset(self):
        return build_panel_queryset(
            manageable_resources(self.request.user),
            self.request.query_params)


class PanelResourceDetailView(PanelAPIMixin, generics.RetrieveUpdateAPIView):
    """
    GET   /api/panel/resources/<id>/ - the whole resource.
    PATCH /api/panel/resources/<id>/ - LB-07: change some fields.
    PUT   /api/panel/resources/<id>/ - change all fields (title required).
    The status cannot be changed here, and a published resource cannot lose
    its title, category, language or file type.
    """
    serializer_class = PanelResourceSerializer

    def get_queryset(self):
        return manageable_resources(self.request.user)


class PanelResourceCategoryView(PanelAPIMixin, APIView):
    """PUT /api/panel/resources/<id>/category/ - LB-08: attach a category.
    Body: {"category": 3}. {"category": null} removes the category."""

    def put(self, request, pk):
        resource = get_object_or_404(
            manageable_resources(request.user), pk=pk)
        body = PanelCategoryAssignSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        attach_category(resource, body.validated_data["category"])
        return Response(PanelResourceSerializer(resource).data)

    def get_queryset(self):
        return build_panel_queryset(
            manageable_resources(self.request.user),
            self.request.query_params)