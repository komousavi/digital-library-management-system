from django.core.management.base import BaseCommand
from library.models import Category, Resource


class Command(BaseCommand):
    help = "Create sample categories and resources for development."

    def handle(self, *args, **options):
        colors = {"ادبیات": "#B6C79E", "تاریخ": "#E8C4A0",
                  "علوم کامپیوتر": "#9EC1D9"}
        cats = {n: Category.objects.update_or_create(
                    name=n, defaults={"color": c})[0]
                for n, c in colors.items()}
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
