from django.core.management.base import BaseCommand

from library.models import Resource


class Command(BaseCommand):
    help = ("Recompute the normalised search columns of every book. Needed "
            "only after bulk changes that skip save() (queryset.update, "
            "bulk_create, raw SQL) or after the normalisation rules change.")

    def handle(self, *args, **options):
        count = 0
        for resource in Resource.objects.all().iterator():
            resource.refresh_search_fields()
            Resource.objects.filter(pk=resource.pk).update(
                **{name: getattr(resource, name)
                   for name in Resource.SEARCH_FIELDS})
            count += 1
        self.stdout.write(self.style.SUCCESS(
            f"Rebuilt search columns for {count} book(s)."))
