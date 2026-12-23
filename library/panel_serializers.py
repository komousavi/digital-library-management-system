"""Input and output shapes of the librarian panel APIs."""
from rest_framework import serializers

from .models import Category, Resource
from .panel_services import (category_name_taken, cleared_published_fields,
                             file_status, publication_problems)


class PanelResourceListSerializer(serializers.ModelSerializer):
    """One row of the panel list. Unlike the reader card it shows the
    publication status (`status`) and the file status (`file_status`)."""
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
    """A whole resource: what the librarian sends to create or edit it and
    what the panel gets back. `status` only changes through the publish and
    archive actions, never here."""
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
    required but may be null to remove the category."""
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), allow_null=True)


class PanelPreviewSerializer(serializers.ModelSerializer):
    """LB-09: how the resource will look to readers, plus what is still
    missing before it can be published."""
    category = serializers.StringRelatedField()
    publication = serializers.SerializerMethodField()

    class Meta:
        model = Resource
        fields = ("id", "title", "authors", "category", "language",
                  "description", "keywords", "file_type", "access_type",
                  "visibility", "is_featured", "publication")

    def get_publication(self, resource):
        problems = publication_problems(resource)
        return {"status": resource.status,
                "ready_to_publish": not problems,
                "missing": list(problems)}


class PanelCategorySerializer(serializers.ModelSerializer):
    """A category with the number of resources in it. The name must be
    unique (ignoring letter case and Persian/Arabic ی and ک)."""
    # Plain CharField: the model's own unique check is case sensitive, so
    # uniqueness is checked in validate_name() instead.
    name = serializers.CharField(max_length=120)
    resource_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ("id", "name", "color", "resource_count")

    def get_resource_count(self, category):
        # The list view annotates the count; create and update do not.
        count = getattr(category, "resource_count", None)
        return category.resources.count() if count is None else count

    def validate_name(self, value):
        value = value.strip()
        pk = self.instance.pk if self.instance else None
        if category_name_taken(value, exclude_pk=pk):
            raise serializers.ValidationError(
                "A category with this name already exists.")
        return value

    def validate_color(self, value):
        return value.upper()