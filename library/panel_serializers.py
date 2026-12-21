"""Input and output shapes of the librarian panel APIs."""
from rest_framework import serializers

from .models import Resource
from .panel_services import file_status


class PanelResourceListSerializer(serializers.ModelSerializer):
    """One row of the panel resource list. Unlike the reader card, it shows
    the publication status (`status`) and the file-processing status
    (`file_status`), because librarians manage drafts and archived
    resources too."""
    category = serializers.StringRelatedField()
    file_status = serializers.SerializerMethodField()

    class Meta:
        model = Resource
        fields = ("id", "title", "authors", "category", "language",
                  "status", "file_status", "access_type", "visibility",
                  "file_type", "is_featured", "created_at")

    def get_file_status(self, resource):
        return file_status(resource)