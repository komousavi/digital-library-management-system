from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [("library", "0009_copy_categories")]

    operations = [migrations.RemoveField("resource", "category")]
