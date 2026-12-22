"""Input and output shapes of the librarian panel APIs."""
from rest_framework import serializers

from .models import Category, Resource
from .panel_services import cleared_published_fields, file_status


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


class PanelResourceSerializer(serializers.ModelSerializer):
    """One whole resource: what the librarian sends to create or edit it,
    and what the panel gets back. `status` can only be changed by the
    publish and archive actions, never here."""
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), allow_null=True, required=False)
    category_name = serializers.SerializerMethodField()
    file_status = serializers.SerializerMethodField()

    class Meta:
        model = Resource
        fields = ("id", "title", "authors", "category", "category_name",
                  "language", "description", "keywords", "file_type",
                  "file_status", "access_type", "visibility", "is_featured",
                  "status", "created_at")
        read_only_fields = ("id", "status", "created_at")

    def get_category_name(self, resource):
        return resource.category.name if resource.category else None

    def get_file_status(self, resource):
        return file_status(resource)

    def validate_language(self, value):
        return value.strip().lower()

    def validate(self, attrs):
        if "status" in self.initial_data:
            raise serializers.ValidationError({
                "status": "The status cannot be set here. "
                          "Use the publish and archive actions."})
        if self.instance is not None:
            problems = cleared_published_fields(self.instance, attrs)
            if problems:
                raise serializers.ValidationError(problems)
        return attrs


class PanelCategoryAssignSerializer(serializers.Serializer):
    """Body of PUT /api/panel/resources/<id>/category/. `category` is
    required, but may be null to remove the category."""
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), allow_null=True)