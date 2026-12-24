"""Add-book form tests (BK-01 to BK-07)."""
import io
import tempfile
from unittest import mock

from django.core.files.storage import FileSystemStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APITestCase

from accounts.models import User
from library.models import Resource
from library.testing import make, titles

PANEL = "/api/panel/resources/"


def png(name="c.png"):
    data = io.BytesIO()
    Image.new("RGB", (20, 30)).save(data, "PNG")
    return SimpleUploadedFile(name, data.getvalue())


class BookFormTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(User.objects.create_user(
            "lib", "lib@example.com", "Pass12345!",
            role=User.Role.LIBRARIAN))
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patcher = mock.patch.object(
            Resource._meta.get_field("cover"), "storage",
            FileSystemStorage(location=folder.name))
        patcher.start()
        self.addCleanup(patcher.stop)

    def create(self, **data):
        return self.client.post(PANEL, {"title": "Book", **data}, format="json")

    def test_new_fields_are_saved(self):
        res = self.create(summary="Short", edition="2nd",
                          isbn="978-3-16-148410-0", publication_year=1400,
                          publication_calendar="jalali")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json()["isbn"], "9783161484100")
        self.assertEqual(
            Resource.objects.get().publication_year_gregorian, 2021)

    def test_bad_values_are_rejected(self):
        for data, field in (
                ({"isbn": "9783161484101"}, "isbn"),
                ({"publication_year": 2000}, "publication_calendar"),
                ({"publication_year": 3000,
                  "publication_calendar": "gregorian"}, "publication_year")):
            res = self.create(**data)
            self.assertEqual(res.status_code, 400)
            self.assertIn(field, res.json())

    def test_year_filter_and_order_mix_calendars(self):
        make("Old", publication_year=2000, publication_calendar="gregorian")
        make("New", publication_year=1400, publication_calendar="jalali")
        make("Unknown")
        url = "/api/resources/"
        data = self.client.get(url + "?ordering=year").json()
        self.assertEqual(titles(data["results"]), ["Old", "New", "Unknown"])
        data = self.client.get(
            url + "?year_from=2020&calendar=gregorian").json()
        self.assertEqual(titles(data["results"]), ["New"])
        self.assertEqual(
            self.client.get(url + "?year_from=2020").status_code, 400)

    def test_cover_upload_show_and_hide(self):
        book = make("Draft", status=Resource.Status.DRAFT)
        url = f"{PANEL}{book.pk}/cover/"
        res = self.client.put(url, {"cover": png()}, format="multipart")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["cover_url"], url)
        image = self.client.get(url)
        self.assertEqual(image.status_code, 200)
        # Reading to the end closes the file (Windows cannot delete open files).
        b"".join(image.streaming_content)
        self.client.force_authenticate(None)
        public = f"/api/resources/{book.pk}/cover/"
        self.assertEqual(self.client.get(public).status_code, 404)

    def test_fake_image_is_rejected(self):
        book = make("Book")
        fake = SimpleUploadedFile("x.png", b"not an image")
        res = self.client.put(
            f"{PANEL}{book.pk}/cover/", {"cover": fake}, format="multipart")
        self.assertEqual(res.status_code, 400)