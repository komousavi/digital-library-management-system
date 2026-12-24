"""Book file APIs of the librarian panel."""
from django.http import FileResponse
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .file_rules import upload_rules
from .file_services import (add_file, current_file, retry_processing,
                            similarity_warnings)
from .panel_serializers import ResourceFileSerializer
from .panel_views import PanelAPIMixin, PanelResourceActionView


class FileUploadSerializer(serializers.Serializer):
    file = serializers.FileField(allow_empty_file=True)


class PanelUploadRulesView(PanelAPIMixin, APIView):
    """GET /api/panel/upload-rules/ - LF-08: the limits, for the app."""

    def get(self, request):
        return Response(upload_rules())


class PanelResourceFileView(PanelResourceActionView):
    """
    GET  /api/panel/resources/<id>/file/ - download the current file.
    POST multipart, field "file"         - upload the first file or replace it.
    """
    parser_classes = [MultiPartParser]

    def get(self, request, pk):
        resource = self.get_resource(request, pk)
        book_file = current_file(resource) or resource.files.first()
        if book_file is None or not book_file.file.storage.exists(
                book_file.file.name):
            raise NotFound("This resource has no file.")
        return FileResponse(
            book_file.file.open("rb"), as_attachment=True,
            filename=f"resource-{resource.pk}.{book_file.file_type}")

    def post(self, request, pk):
        resource = self.get_resource(request, pk)
        body = FileUploadSerializer(data=request.data)
        body.is_valid(raise_exception=True)
        book_file = add_file(
            resource, body.validated_data["file"], request.user)
        data = ResourceFileSerializer(book_file).data
        data["warnings"] = similarity_warnings(resource)
        return Response(data, status=201)


class PanelResourceFileRetryView(PanelResourceActionView):
    """POST /api/panel/resources/<id>/file/retry/ - LF-14."""

    def post(self, request, pk):
        book_file = retry_processing(self.get_resource(request, pk))
        return Response(ResourceFileSerializer(book_file).data)


class PanelResourceFileVersionsView(PanelResourceActionView):
    """GET /api/panel/resources/<id>/file/versions/ - newest first."""

    def get(self, request, pk):
        resource = self.get_resource(request, pk)
        return Response(ResourceFileSerializer(
            resource.files.all(), many=True).data)
