from django.contrib import admin

from .models import Author, Category, Publisher, Resource

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "status", "requested_by")
    list_filter = ("status",)


@admin.register(Author, Publisher)
class ContributorAdmin(admin.ModelAdmin):
    list_display = ("name", "status", "requested_by")
    list_filter = ("status",)
    search_fields = ("name",)


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "authors", "category", "status", "visibility",
                    "access_type", "file_type", "is_featured")
    list_filter = ("status", "visibility", "access_type", "file_type",
                   "is_featured", "categories")
    search_fields = ("title", "authors", "keywords")
    filter_horizontal = ("categories", "author_list")
    readonly_fields = ("authors",)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "publisher":
            kwargs["queryset"] = Publisher.objects.filter(
                status=Publisher.Status.APPROVED)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if db_field.name == "categories":
            kwargs["queryset"] = Category.objects.filter(
                status=Category.Status.APPROVED)
        if db_field.name == "author_list":
            kwargs["queryset"] = Author.objects.filter(
                status=Author.Status.APPROVED)
        return super().formfield_for_manytomany(db_field, request, **kwargs)
