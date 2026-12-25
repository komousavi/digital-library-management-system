import re

from django.db import migrations

from library.search import normalize_text


def link_authors(apps, schema_editor):
    """AP-04: turns the old author texts into approved Author records."""
    Resource = apps.get_model("library", "Resource")
    Author = apps.get_model("library", "Author")
    for resource in Resource.objects.exclude(authors="").iterator():
        for part in re.split(r"[,،;؛]", resource.authors):
            name = " ".join(part.split())[:200]
            norm = normalize_text(name)[:200]
            if not norm:
                continue
            author, _ = Author.objects.get_or_create(
                name_norm=norm, defaults={"name": name})
            resource.author_list.add(author)


class Migration(migrations.Migration):

    dependencies = [("library", "0011_author_publisher")]

    # The old text column is not changed, so going back loses nothing.
    operations = [migrations.RunPython(link_authors, migrations.RunPython.noop)]
