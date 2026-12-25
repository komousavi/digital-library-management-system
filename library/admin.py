from django.contrib import admin

from .models import Category, Resource

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "status", "requested_by")
    list_filter = ("status",)


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "authors", "category", "status", "visibility",
                    "access_type", "file_type", "is_featured")
    list_filter = ("status", "visibility", "access_type", "file_type",
                   "is_featured", "categories")
    search_fields = ("title", "authors", "keywords")
    filter_horizontal = ("categories",)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if db_field.name == "categories":
            kwargs["queryset"] = Category.objects.filter(
                status=Category.Status.APPROVED)
        return super().formfield_for_manytomany(db_field, request, **kwargs)
