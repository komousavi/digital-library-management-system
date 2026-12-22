from django.contrib import admin

from .models import Category, Resource

admin.site.register(Category)


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "authors", "category", "status", "visibility",
                    "access_type", "file_type", "is_featured")
    list_filter = ("status", "visibility", "access_type", "file_type",
                   "is_featured", "category")
    search_fields = ("title", "authors", "keywords")
