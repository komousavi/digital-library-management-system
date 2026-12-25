"""Input and output shapes of the librarian panel APIs."""
from django.urls import reverse
from rest_framework import serializers

from .book_fields import clean_isbn, year_range
from .category_services import approved_categories, category_name_taken
from .models import (Author, Category, Publisher, Resource,
                     ResourceFile)
from .panel_services import (cleared_published_fields,
                             file_status, publication_problems)


class ResourceFileSerializer(serializers.ModelSerializer):
    """One file version. The storage path and the text are never returned."""
    has_text = serializers.SerializerMethodField()

    class Meta:
        model = ResourceFile
        fields = ("version", "file_type", "size", "original_name", "status",
                  "error_message", "has_text", "uploaded_by", "uploaded_at",
                  "processed_at")

    def get_has_text(self, book_file):
        return bool(book_file.extracted_text)


class PanelResourceListSerializer(serializers.ModelSerializer):
    """One row of the panel list. Unlike the reader card it shows the
    publication status (`status`) and the file status (`file_status`)."""
    category = serializers.StringRelatedField()
    categories = serializers.StringRelatedField(many=True)
    file_status = serializers.SerializerMethodField()

    class Meta:
        model = Resource
        fields = ("id", "title", "authors", "category", "categories",
                  "language", "status", "file_status", "access_type", "visibility",
                  "file_type", "is_featured", "created_at")

    def get_file_status(self, resource):
        return file_status(resource)


class PanelResourceSerializer(serializers.ModelSerializer):
    """A whole resource: what the librarian sends to create or edit it and
    what the panel gets back. `status` only changes through the publish and
    archive actions, never here."""
    # "categories" takes a list; "category" is the short form for one.
    category = serializers.PrimaryKeyRelatedField(
        queryset=approved_categories(), allow_null=True, required=False)
    categories = serializers.PrimaryKeyRelatedField(
        queryset=approved_categories(), many=True, required=False)
    category_name = serializers.SerializerMethodField()
    # AP-04: only approved authors and publishers can be selected.
    author_ids = serializers.PrimaryKeyRelatedField(
        source="author_list", many=True, required=False,
        queryset=Author.objects.filter(status=Author.Status.APPROVED))
    publisher = serializers.PrimaryKeyRelatedField(
        allow_null=True, required=False,
        queryset=Publisher.objects.filter(status=Publisher.Status.APPROVED))
    publisher_name = serializers.StringRelatedField(source="publisher")
    file_status = serializers.SerializerMethodField()
    # longer than the column: hyphens are removed before saving
    isbn = serializers.CharField(
        max_length=20, required=False, allow_blank=True)
    cover_url = serializers.SerializerMethodField()

    class Meta:
        model = Resource
        fields = ("id", "title", "authors", "author_ids", "publisher",
                  "publisher_name", "category", "category_name",
                  "categories",
                  "summary", "isbn", "edition", "publication_year",
                  "publication_calendar", "cover_url", "language",
                  "description", "keywords", "file_type", "file_status",
                  "access_type", "visibility", "is_featured", "status",
                  "created_at")
        read_only_fields = ("id", "authors", "status", "created_at")

    def get_category_name(self, resource):
        return resource.category.name if resource.category else None

    def get_file_status(self, resource):
        return file_status(resource)

    def get_cover_url(self, resource):
        if not resource.cover:
            return None
        return reverse("panel-resource-cover", args=[resource.pk])

    def validate_isbn(self, value):
        return clean_isbn(value)

    def _validate_year(self, attrs):
        """Year and calendar come together and the year must be in range."""
        if not {"publication_year", "publication_calendar"} & set(attrs):
            return
        year, calendar = (
            attrs.get(name, getattr(self.instance, name, None))
            for name in ("publication_year", "publication_calendar"))
        if year is None and not calendar:
            return
        if year is None:
            raise serializers.ValidationError(
                {"publication_year": "Enter the year for this calendar."})
        if not calendar:
            raise serializers.ValidationError(
                {"publication_calendar": "Choose gregorian or jalali."})
        low, high = year_range(calendar)
        if not low <= year <= high:
            raise serializers.ValidationError({
                "publication_year": f"The year must be between {low} "
                                    f"and {high}."})

    def validate_language(self, value):
        return value.strip().lower()

    def validate(self, attrs):
        if "status" in self.initial_data:
            raise serializers.ValidationError({
                "status": "The status cannot be set here. "
                          "Use the publish and archive actions."})
        if "authors" in self.initial_data:
            raise serializers.ValidationError({
                "authors": "Choose authors with author_ids."})
        self._validate_year(attrs)
        if "category" in attrs:
            if "categories" in attrs:
                raise serializers.ValidationError({
                    "categories": "Send category or categories, not both."})
            category = attrs.pop("category")
            attrs["categories"] = [category] if category else []
        if (self.instance is not None and "file_type" in attrs
                and attrs["file_type"] != self.instance.file_type
                and self.instance.files.exists()):
            raise serializers.ValidationError({
                "file_type": "The file type comes from the uploaded file."})
        if self.instance is not None:
            changes = dict(attrs)
            if "categories" in changes:
                changes["category"] = next(iter(changes["categories"]), None)
            problems = cleared_published_fields(self.instance, changes)
            if problems:
                raise serializers.ValidationError(problems)
        return attrs


class PanelCategoryAssignSerializer(serializers.Serializer):
    """Body of PUT /api/panel/resources/<id>/category/:
    {"categories": [1, 2]} or {"category": 1}. null or [] removes them."""
    category = serializers.PrimaryKeyRelatedField(
        queryset=approved_categories(), allow_null=True, required=False)
    categories = serializers.PrimaryKeyRelatedField(
        queryset=approved_categories(), many=True, required=False)

    def validate(self, attrs):
        if len(attrs) != 1:
            raise serializers.ValidationError({
                "category": "Send either category or categories."})
        if "category" in attrs:
            category = attrs.pop("category")
            attrs["categories"] = [category] if category else []
        return attrs


class PanelPreviewSerializer(serializers.ModelSerializer):
    """LB-09: how the resource will look to readers, plus what is still
    missing before it can be published."""
    category = serializers.StringRelatedField()
    categories = serializers.StringRelatedField(many=True)
    publisher = serializers.StringRelatedField()
    publication = serializers.SerializerMethodField()

    class Meta:
        model = Resource
        fields = ("id", "title", "authors", "publisher", "category",
                  "categories", "language", "description", "keywords", "file_type", "access_type",
                  "visibility", "is_featured", "summary", "isbn", "edition",
                  "publication_year", "publication_calendar", "publication")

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
    pending_change = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ("id", "name", "color", "resource_count", "status",
                  "rejection_reason", "pending_change")
        read_only_fields = ("status", "rejection_reason")

    def get_pending_change(self, category):
        return getattr(category, "pending_change", None)

    def get_resource_count(self, category):
        # The list view annotates the count; create and update do not.
        count = getattr(category, "resource_count", None)
        return category.resources.count() if count is None else count

    def validate_name(self, value):
        value = value.strip()
        pk = self.instance.pk if self.instance else None
        if category_name_taken(value, exclude_pk=pk,
                               ignore_rejected=pk is None):
            raise serializers.ValidationError(
                "A category with this name already exists.")
        return value

    def validate_color(self, value):
        return value.upper()


class CategoryRejectSerializer(serializers.Serializer):
    reason = serializers.CharField(
        max_length=300, required=False, allow_blank=True, default="")
