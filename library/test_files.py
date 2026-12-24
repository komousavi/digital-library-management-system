"""File and data management tests (LF-05 to LF-16)."""
import io
import tempfile
import zipfile
from unittest import mock

from django.core.files.storage import FileSystemStorage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from pypdf import PdfWriter
from rest_framework.test import APITestCase

from accounts.models import User
from library.models import Resource, ResourceFile
from library.testing import make

PANEL = "/api/panel/resources/"


def pdf(name="book.pdf", pages=1):
    writer, data = PdfWriter(), io.BytesIO()
    for _ in range(pages):
        writer.add_blank_page(width=100, height=100)
    writer.write(data)
    return SimpleUploadedFile(name, data.getvalue())


def epub(name="book.epub"):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as book:
        book.writestr("mimetype", "application/epub+zip")
        book.writestr("page.xhtml", "<p>Hello library</p>")
    return SimpleUploadedFile(name, data.getvalue())


class BookFileTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(User.objects.create_user(
            "lib", "lib@example.com", "Pass12345!", role=User.Role.LIBRARIAN))
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patcher = mock.patch.object(
            ResourceFile._meta.get_field("file"), "storage",
            FileSystemStorage(location=folder.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.book = make("Book", status=Resource.Status.DRAFT)

    def url(self, suffix="", book=None):
        return f"{PANEL}{(book or self.book).pk}/file/{suffix}"

    def upload(self, file, book=None):
        return self.client.post(
            self.url(book=book), {"file": file}, format="multipart")

    def test_upload_and_download(self):
        res = self.upload(epub())
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json()["status"], "succeeded")
        self.assertTrue(res.json()["has_text"])
        download = self.client.get(self.url())
        self.assertEqual(download.status_code, 200)
        # Reading to the end closes the file (Windows cannot delete open files).
        b"".join(download.streaming_content)

    def test_invalid_files_are_rejected(self):
        for file in (SimpleUploadedFile("a.pdf", b"not a pdf"),
                     SimpleUploadedFile("a.txt", b"%PDF-1.7"),
                     pdf("a.epub"),
                     SimpleUploadedFile("a.pdf", b"")):
            res = self.upload(file)
            self.assertEqual(res.status_code, 400)
            self.assertIn("file", res.json())
        self.assertFalse(ResourceFile.objects.exists())

    @override_settings(MAX_BOOK_FILE_BYTES=10)
    def test_size_limit(self):
        self.assertEqual(self.upload(pdf()).status_code, 400)
        rules = self.client.get("/api/panel/upload-rules/").json()
        self.assertEqual(rules["max_size_bytes"], 10)

    def test_same_content_is_rejected_but_same_title_only_warns(self):
        self.upload(pdf())
        twin = make("Book", status=Resource.Status.DRAFT)
        self.assertEqual(self.upload(pdf("x.pdf"), twin).status_code, 400)
        res = self.upload(pdf(pages=2), twin)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(len(res.json()["warnings"]), 1)

    def test_replace_keeps_the_previous_version(self):
        self.upload(pdf())
        self.upload(pdf(pages=2))
        versions = self.client.get(self.url("versions/")).json()
        self.assertEqual([v["version"] for v in versions], [2, 1])

    def test_failed_processing_can_be_retried(self):
        broken = SimpleUploadedFile("a.pdf", b"%PDF-1.7 broken")
        with self.assertLogs("library.file_processing", "ERROR"):
            self.assertEqual(self.upload(broken).json()["status"], "failed")
        res = self.client.get(f"{PANEL}?file_status=failed")
        self.assertEqual(res.json()["count"], 1)
        with mock.patch("library.file_processing._pdf_text",
                        return_value="ok"):
            res = self.client.post(self.url("retry/"))
        self.assertEqual(res.json()["status"], "succeeded")

    def test_publishing_needs_a_processed_file(self):
        self.book.file_type = "pdf"
        self.book.save()
        res = self.client.post(f"{PANEL}{self.book.pk}/publish/")
        self.assertIn("file", res.json())

    def test_members_cannot_reach_files(self):
        self.client.force_authenticate(User.objects.create_user("m"))
        self.assertEqual(self.upload(pdf()).status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url()).status_code, 401)
