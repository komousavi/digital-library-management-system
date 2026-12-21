"""Input and output shapes of the librarian panel APIs."""
from rest_framework import serializers

from .models import Resource


class PanelResourceListSerializer(serializers.ModelSerializer):
    """One row of the panel resource list. Unlike the reader card, it shows
    the publication status and the visibility, because librarians manage
    drafts and archived resources too."""
    category = serializers.StringRelatedField()

    class Meta:
        model = Resource
        fields = ("id", "title", "authors", "category", "language",
                  "status", "access_type", "visibility", "file_type",
                  "is_featured", "created_at")