from rest_framework import serializers
from .models import Category, Resource


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "color")


class ResourceCardSerializer(serializers.ModelSerializer):
    """Only the fields the home screen needs - nothing private."""
    category = serializers.StringRelatedField()

    class Meta:
        model = Resource
        fields = ("id", "title", "authors", "category", "language")
