from django.contrib import admin
from .models import Category, Resource

admin.site.register(Category)


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "authors", "category", "status",
                    "access_policy", "is_featured")
    list_filter = ("status", "access_policy", "is_featured", "category")
    search_fields = ("title", "authors")
