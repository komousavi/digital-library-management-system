from django.core.management.base import BaseCommand

from access.services import expire_entitlements


class Command(BaseCommand):
    help = "Mark finished subscriptions and researcher accesses as EXPIRED."

    def handle(self, *args, **options):
        subs, res = expire_entitlements()
        self.stdout.write(self.style.SUCCESS(
            f"Expired {subs} subscription(s) and {res} researcher access(es)."))
