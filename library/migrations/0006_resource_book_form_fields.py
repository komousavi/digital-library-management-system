
import library.book_fields
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("library", "0005_resource_search_columns"),
        ("library", "0005_alter_resource_access_type"),
    ]

    operations = [
        migrations.AddField(
            model_name="resource",
            name="cover",
            field=models.ImageField(
                blank=True,
                storage=library.book_fields.cover_storage,
                upload_to="covers/",
            ),
        ),
        migrations.AddField(
            model_name="resource",
            name="edition",
            field=models.CharField(
                blank=True,
                max_length=100,
            ),
        ),
        migrations.AddField(
            model_name="resource",
            name="isbn",
            field=models.CharField(
                blank=True,
                max_length=13,
            ),
        ),
        migrations.AddField(
            model_name="resource",
            name="publication_calendar",
            field=models.CharField(
                blank=True,
                choices=[
                    ("gregorian", "میلادی"),
                    ("jalali", "شمسی"),
                ],
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name="resource",
            name="publication_year",
            field=models.PositiveSmallIntegerField(
                blank=True,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="resource",
            name="publication_year_gregorian",
            field=models.PositiveSmallIntegerField(
                blank=True,
                db_index=True,
                editable=False,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="resource",
            name="summary",
            field=models.TextField(
                blank=True,
                max_length=1000,
            ),
        ),
    ]
