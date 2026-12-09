from django.core.management.base import BaseCommand
from library.models import Category, Resource


class Command(BaseCommand):
    help = "Create sample categories and resources for development."

    def handle(self, *args, **options):
        cats = {n: Category.objects.get_or_create(name=n)[0]
                for n in ["ادبیات", "تاریخ", "علوم کامپیوتر"]}
        samples = [
            ("بوف کور", "صادق هدایت", "ادبیات", True, "published", "public"),
            ("تاریخ بیهقی", "ابوالفضل بیهقی", "تاریخ", True, "published", "public"),
            ("مهندسی نرم‌افزار", "سامرویل", "علوم کامپیوتر", False, "published", "registered"),
            ("کتاب در دست آماده‌سازی", "", "ادبیات", False, "draft", "public"),
        ]
        for title, authors, cat, featured, status, access in samples:
            Resource.objects.get_or_create(
                title=title,
                defaults=dict(authors=authors, category=cats[cat],
                              is_featured=featured, language="fa",
                              status=status, access_policy=access))
        self.stdout.write(self.style.SUCCESS("Sample data created."))
