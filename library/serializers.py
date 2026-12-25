import re

from django.urls import reverse
from rest_framework import serializers

from .models import Category, Resource
from .services.access_control import check_content_access


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "color")


class AuthorSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class ResourceCardSerializer(serializers.ModelSerializer):
    """What a book card on a list needs - nothing private."""
    category = serializers.StringRelatedField()
    categories = CategorySerializer(many=True, read_only=True)
    cover_url = serializers.SerializerMethodField()
    author_list = AuthorSerializer(many=True, read_only=True)
    publisher = serializers.StringRelatedField()

    class Meta:
        model = Resource
        fields = ("id", "title", "authors", "author_list", "publisher",
                  "category", "categories", "language", "access_type", "file_type", "publication_year",
                  "publication_calendar", "cover_url", "summary")

    def get_cover_url(self, obj):
        # a path: the app puts the server address in front of it
        return reverse("resource-cover", args=[obj.pk]) if obj.cover else None


class ResourceDetailSerializer(ResourceCardSerializer):
    category = serializers.StringRelatedField()
    keywords = serializers.SerializerMethodField()
    can_read = serializers.SerializerMethodField()
    can_read_reason = serializers.SerializerMethodField()
    can_download = serializers.SerializerMethodField()
    can_download_reason = serializers.SerializerMethodField()

    class Meta:
        model = Resource
        fields = ("id", "title", "authors", "author_list", "publisher",
                  "category", "category_id",
                  "categories",
                  "language", "description", "keywords", "file_type",
                  "summary", "isbn", "edition", "publication_year",
                  "publication_calendar", "cover_url",
                  "access_type", "visibility", "created_at",
                  "can_read", "can_read_reason",
                  "can_download", "can_download_reason")

    def get_keywords(self, obj):
        # stored as "a, b، c" -> ["a", "b", "c"]
        return [k.strip() for k in re.split(r"[,،]", obj.keywords) if k.strip()]

    def _check(self, obj, operation):
        cache = self.context.setdefault("_access_cache", {})
        key = (obj.pk, operation)
        if key not in cache:
            user = self.context["request"].user
            cache[key] = check_content_access(user, obj, operation)
        return cache[key]

    def get_can_read(self, obj):
        return self._check(obj, "read")[0]

    def get_can_read_reason(self, obj):
        return self._check(obj, "read")[1]

    def get_can_download(self, obj):
        return self._check(obj, "download")[0]

    def get_can_download_reason(self, obj):
        return self._check(obj, "download")[1]