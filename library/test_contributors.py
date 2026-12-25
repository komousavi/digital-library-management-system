"""Authors and publishers (AP-02 to AP-08, AP-12)."""
from rest_framework.test import APITestCase

from accounts.models import User
from library.models import Author, Publisher, Resource
from library.testing import make, titles

PANEL = "/api/panel/"


class ContributorTests(APITestCase):
    def setUp(self):
        self.librarian = User.objects.create_user(
            "lib", "lib@example.com", role=User.Role.LIBRARIAN)
        self.admin = User.objects.create_user(
            "boss", "boss@example.com", role=User.Role.ADMIN)
        self.client.force_authenticate(self.librarian)

    def request_item(self, kind="author", name="صادق هدایت"):
        return self.client.post(f"{PANEL}{kind}-requests/", {"name": name})

    def test_request_and_approve(self):
        for kind in ("author", "publisher"):
            self.client.force_authenticate(self.librarian)
            data = self.request_item(kind).json()
            self.assertEqual(data["status"], "pending")
            url = f"{PANEL}{kind}s/{data['id']}/approve/"
            self.assertEqual(self.client.post(url).status_code, 403)
            self.client.force_authenticate(self.admin)
            self.assertEqual(self.client.post(url).json()["status"],
                             "approved")

    def test_duplicate_names_are_detected(self):
        self.request_item(name="علی كريمي")
        self.assertEqual(
            self.request_item(name="  علی   کریمی ").status_code, 400)
        self.assertEqual(Author.objects.count(), 1)

    def test_pending_items_cannot_be_selected(self):
        author = self.request_item().json()["id"]
        publisher = self.request_item("publisher").json()["id"]
        for body in ({"author_ids": [author]}, {"publisher": publisher}):
            res = self.client.post(
                f"{PANEL}resources/", {"title": "A", **body}, format="json")
            self.assertEqual(res.status_code, 400)

    def test_free_text_author_is_rejected(self):
        res = self.client.post(
            f"{PANEL}resources/", {"title": "A", "authors": "X"})
        self.assertIn("authors", res.json())

    def test_book_relations_search_and_rename(self):
        first = Author.objects.create(name="Ali")
        second = Author.objects.create(name="Sara")
        publisher = Publisher.objects.create(name="نشر نی")
        res = self.client.post(f"{PANEL}resources/", {
            "title": "B", "author_ids": [first.pk, second.pk],
            "publisher": publisher.pk}, format="json")
        self.assertEqual(res.json()["authors"], "Ali، Sara")
        Resource.objects.update(status="published", access_type="public")
        for query in ("author=sara", "publisher=نی"):
            found = self.client.get(f"/api/resources/?{query}").json()
            self.assertEqual(titles(found["results"]), ["B"])
        second.name = "Mina"
        second.save()
        detail = self.client.get(f"/api/resources/{res.json()['id']}/").json()
        self.assertEqual(detail["authors"], "Ali، Mina")
        self.assertEqual(detail["publisher"], "نشر نی")

    def test_removing_authors_updates_the_text(self):
        book = make("C")
        book.author_list.add(Author.objects.create(name="Ali"))
        book.author_list.clear()
        book.refresh_from_db()
        self.assertEqual(book.authors, "")
