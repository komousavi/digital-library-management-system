"""Librarian panel APIs. Every URL starts with /api/panel/."""
from rest_framework import generics
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminUserRole, IsLibrarianUserRole

from .models import Resource
from .panel_serializers import (PanelCategoryAssignSerializer,
                                PanelCategorySerializer,
                                PanelPreviewSerializer,
                                PanelResourceListSerializer,
                                PanelResourceSerializer)
from .panel_services import (archive_resource, attach_category,
                             build_panel_queryset, categories_with_counts,
                             delete_category, manageable_resources,
                             publish_resource)
from .views import ResourcePagination


class PanelAPIMixin:
    """LB-03: every panel view must inherit this mixin, so none can forget
    the role check. Guests get 401 and ordinary members get 403."""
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
    Different parameters are combined with AND, several values inside one
    parameter with OR.

    POST /api/panel/resources/ - LB-06: create a resource. Only the title
    is required and the new resource is always a draft.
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
    """
    serializer_class = PanelResourceSerializer

    def get_queryset(self):
        return manageable_resources(self.request.user)


class PanelResourceActionView(PanelAPIMixin, APIView):
    """Base of the actions on one resource: finds the resource inside the
    librarian scope (404 otherwise)."""

    def get_resource(self, request, pk):
        try:
            return manageable_resources(request.user).get(pk=pk)
        except Resource.DoesNotExist:
            raise NotFound() from None


class PanelResourceCategoryView(PanelResourceActionView):
    """PUT /api/panel/resources/<id>/category/ - LB-08: attach a category.
    Body {"category": 3}; {"category": null} removes it."""

    def put(self, request, pk):
        resource = self.get_resource(request, pk)
        body = PanelCategoryAssignSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        attach_category(resource, body.validated_data["category"])
        return Response(PanelResourceSerializer(resource).data)


class PanelResourcePreviewView(PanelResourceActionView):
    """GET /api/panel/resources/<id>/preview/ - LB-09: the resource as
    readers will see it and what is missing before it can be published."""

    def get(self, request, pk):
        resource = self.get_resource(request, pk)
        return Response(PanelPreviewSerializer(resource).data)


class PanelResourcePublishView(PanelResourceActionView):
    """POST /api/panel/resources/<id>/publish/ - LB-10: publish a draft or
    archived resource; 400 with the missing fields while it is incomplete."""

    def post(self, request, pk):
        resource = publish_resource(self.get_resource(request, pk))
        return Response(PanelResourceSerializer(resource).data)


class PanelResourceArchiveView(PanelResourceActionView):
    """POST /api/panel/resources/<id>/archive/ - LB-11: readers lose access,
    nothing is deleted."""

    def post(self, request, pk):
        resource = archive_resource(self.get_resource(request, pk))
        return Response(PanelResourceSerializer(resource).data)


class PanelCategoryListView(PanelAPIMixin, generics.ListCreateAPIView):
    """
    GET  /api/panel/categories/ - every category with its resource count
         (a short list, so no paging). Unlike /api/categories/ it also
         shows empty categories.
    POST /api/panel/categories/ - create a category {"name", "color"}.
    """
    serializer_class = PanelCategorySerializer
    pagination_class = None

    def get_queryset(self):
        return categories_with_counts()


class PanelCategoryDetailView(PanelAPIMixin,
                              generics.RetrieveUpdateDestroyAPIView):
    """
    GET / PATCH / PUT /api/panel/categories/<id>/ - read or edit a category.
    DELETE removes an EMPTY category and is allowed for admins only,
    because a permanent delete is an admin operation.
    """
    serializer_class = PanelCategorySerializer

    def get_queryset(self):
        return categories_with_counts()

    def get_permissions(self):
        permissions = super().get_permissions()
        if self.request.method == "DELETE":
            permissions.append(IsAdminUserRole())
        return permissions

    def perform_destroy(self, instance):
        delete_category(instance)