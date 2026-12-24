"""Cover image APIs (upload, remove and show)."""
from django.db import transaction
from django.http import FileResponse
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .book_fields import validate_cover
from .panel_serializers import PanelResourceSerializer
from .panel_views import PanelResourceActionView
from .services.access_control import visible_resources


class CoverUploadSerializer(serializers.Serializer):
    cover = serializers.FileField()

    def validate_cover(self, value):
        return validate_cover(value)


def cover_response(resource):
    if not resource.cover or not resource.cover.storage.exists(
            resource.cover.name):
        raise NotFound("This resource has no cover image.")
    return FileResponse(resource.cover.open("rb"))


def delete_after_commit(storage, name):
    if name:
        transaction.on_commit(lambda: storage.delete(name))


class PanelResourceCoverView(PanelResourceActionView):
    """
    GET    /api/panel/resources/<id>/cover/ - the image (any status).
    PUT    multipart, field "cover"        - add or replace the cover.
    DELETE                                 - remove the cover.
    """
    parser_classes = [MultiPartParser]

    def get(self, request, pk):
        return cover_response(self.get_resource(request, pk))

    def put(self, request, pk):
        resource = self.get_resource(request, pk)
        body = CoverUploadSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        old_name = resource.cover.name
        # The old file is removed only after the new one is saved.
        resource.cover = body.validated_data["cover"]
        resource.save(update_fields=["cover"])
        delete_after_commit(resource.cover.storage, old_name)
        return Response(PanelResourceSerializer(resource).data)

    def delete(self, request, pk):
        resource = self.get_resource(request, pk)
        old_name = resource.cover.name
        resource.cover = ""
        resource.save(update_fields=["cover"])
        delete_after_commit(resource.cover.storage, old_name)
        return Response(status=204)


class ResourceCoverView(APIView):
    """GET /api/resources/<id>/cover/ - a book the user may not see gives
    the same 404 as a book that does not exist."""
    permission_classes = [AllowAny]

    def get(self, request, pk):
        resource = visible_resources(request.user).filter(pk=pk).first()
        if resource is None:
            raise NotFound()
        return cover_response(resource)