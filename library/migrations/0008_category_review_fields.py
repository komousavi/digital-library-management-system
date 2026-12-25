import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def user_link():
    return models.ForeignKey(
        blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
        related_name="+", to=settings.AUTH_USER_MODEL)


class Migration(migrations.Migration):

    dependencies = [
        ("library", "0007_resource_file"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField("category", "status", models.CharField(
            choices=[("approved", "تأییدشده"), ("pending", "در انتظار تأیید"),
                     ("rejected", "ردشده")],
            default="approved", max_length=10)),
        migrations.AddField("category", "requested_by", user_link()),
        migrations.AddField("category", "reviewed_by", user_link()),
        migrations.AddField("category", "reviewed_at", models.DateTimeField(
            blank=True, null=True)),
        migrations.AddField("category", "rejection_reason", models.CharField(
            blank=True, max_length=300)),
        # A temporary name, so the old column and the new relation can coexist.
        migrations.AlterField("resource", "category", models.ForeignKey(
            blank=True, null=True,
            on_delete=django.db.models.deletion.SET_NULL,
            related_name="+", to="library.category")),
        migrations.AddField("resource", "categories", models.ManyToManyField(
            blank=True, related_name="resources", to="library.category")),
    ]
