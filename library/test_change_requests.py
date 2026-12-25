"""Edit and delete requests (CR-02 to CR-06, CR-09)."""
from rest_framework.test import APITestCase

from accounts.models import User
from library.models import Author, Category, Publisher
from library.testing import make

PANEL = "/api/panel/"
REQUESTS = f"{PANEL}change-requests/"


class ChangeRequestTests(APITestCase):
    def setUp(self):
        self.librarian = User.objects.create_user(
            "lib", "lib@example.com", role=User.Role.LIBRARIAN)
        self.admin = User.objects.create_user(
            "boss", "boss@example.com", role=User.Role.ADMIN)
        self.author = Author.objects.create(name="Ali")
        self.client.force_authenticate(self.librarian)

    def ask(self, kind="edit", target="author", item=None, **data):
        return self.client.post(REQUESTS, {
            "type": kind, "target": target,
            "target_id": (item or self.author).pk, **data})

    def review(self, pk, action="approve"):
        self.client.force_authenticate(self.admin)
        return self.client.post(f"{REQUESTS}{pk}/{action}/")

    def test_edit_waits_for_the_admin(self):
        book = make("B")
        book.author_list.add(self.author)
        data = self.ask(name="Reza").json()
        self.assertEqual(data["linked_books"], 1)
        item = self.client.get(f"{PANEL}authors/{self.author.pk}/").json()
        self.assertEqual(
            (item["name"], item["pending_change"]), ("Ali", "edit"))
        self.assertEqual(self.review(data["id"]).status_code, 200)
        book.refresh_from_db()
        self.assertEqual(book.authors, "Reza")

    def test_librarian_cannot_change_or_review_directly(self):
        url = f"{PANEL}authors/{self.author.pk}/"
        self.assertEqual(
            self.client.patch(url, {"name": "X"}).status_code, 403)
        self.assertEqual(self.client.delete(url).status_code, 403)
        pk = self.ask(name="X").json()["id"]
        res = self.client.post(f"{REQUESTS}{pk}/approve/")
        self.assertEqual(res.status_code, 403)

    def test_one_pending_request_and_reject_keeps_the_item(self):
        pk = self.ask(name="X").json()["id"]
        self.assertEqual(self.ask(name="Y").status_code, 400)
        self.assertEqual(self.review(pk, "reject").json()["status"],
                         "rejected")
        self.assertEqual(self.review(pk).status_code, 400)
        self.author.refresh_from_db()
        self.assertEqual(self.author.name, "Ali")

    def test_used_items_cannot_be_deleted(self):
        history = Category.objects.create(name="History")
        publisher = Publisher.objects.create(name="Ney")
        book = make("B", category=history, publisher=publisher)
        book.author_list.add(self.author)
        items = (("category", "categories", history),
                 ("author", "authors", self.author),
                 ("publisher", "publishers", publisher))
        for target, path, item in items:
            self.client.force_authenticate(self.librarian)
            self.assertEqual(
                self.ask("delete", target, item).status_code, 400)
            self.client.force_authenticate(self.admin)
            res = self.client.delete(f"{PANEL}{path}/{item.pk}/")
            self.assertEqual(res.status_code, 400)

    def test_delete_is_checked_again_on_approval(self):
        pk = self.ask("delete").json()["id"]
        book = make("B")
        book.author_list.add(self.author)
        self.assertEqual(self.review(pk).status_code, 400)
        book.author_list.clear()
        self.assertEqual(self.review(pk).status_code, 200)
        self.assertFalse(Author.objects.exists())

    def test_same_name_is_rejected(self):
        Author.objects.create(name="Sara")
        self.assertEqual(self.ask(name="SARA").status_code, 400)
