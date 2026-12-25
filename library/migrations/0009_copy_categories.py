from django.db import migrations


def copy_forward(apps, schema_editor):
    """Keeps the category that every existing book already has."""
    Resource = apps.get_model("library", "Resource")
    for resource in Resource.objects.exclude(category=None).iterator():
        resource.categories.add(resource.category_id)


def copy_backward(apps, schema_editor):
    Resource = apps.get_model("library", "Resource")
    for resource in Resource.objects.iterator():
        first = resource.categories.order_by("name").first()
        if first:
            resource.category = first
            resource.save(update_fields=["category"])


class Migration(migrations.Migration):

    dependencies = [("library", "0008_category_review_fields")]

    operations = [migrations.RunPython(copy_forward, copy_backward)]
