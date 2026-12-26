"""The sample data command fills every field and can run twice."""
import shutil
import tempfile
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase, override_settings

from library.book_fields import clean_isbn
from library.models import Resource

from library.management.commands import sample_books


class SeedFullBooksTests(TestCase):
    def test_every_field_is_filled_and_rerun_is_safe(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        from library import models
        storage = models.Resource._meta.get_field("cover").storage
        old = storage.location
        storage.__dict__.pop("base_location", None)
        storage.__dict__.pop("location", None)
        storage._location = tmp
        self.addCleanup(setattr, storage, "_location", old)
        call_command("seed_library", verbosity=0)
        call_command("seed_library", verbosity=0)
        for title, *_ in sample_books.BOOKS:
            self.assertEqual(Resource.objects.filter(title=title).count(), 1)
            r = Resource.objects.get(title=title)
            for field in ("summary", "isbn", "edition", "language",
                          "file_type", "access_type", "keywords",
                          "description", "authors", "publication_calendar"):
                self.assertTrue(getattr(r, field), (title, field))
            self.assertEqual(clean_isbn(r.isbn), r.isbn)
            self.assertTrue(r.cover and r.publisher and r.publication_year)
            self.assertTrue(r.publication_year_gregorian)
            self.assertTrue(r.categories.exists() and r.author_list.exists())
            self.assertTrue(r.title_norm and r.authors_norm)
