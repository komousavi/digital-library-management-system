"""Category requests, permissions and relations (CAT-02 to CAT-12)."""
from rest_framework.test import APITestCase

from accounts.models import User
from library.models import Category, Resource
from library.testing import make, titles

PANEL = "/api/panel/"


class CategoryTests(APITestCase):
    def setUp(self):
        self.librarian = User.objects.create_user(
            "lib", "lib@example.com", role=User.Role.LIBRARIAN)
        self.admin = User.objects.create_user(
            "boss", "boss@example.com", role=User.Role.ADMIN)
        self.history = Category.objects.create(name="History")
        self.math = Category.objects.create(name="Math")
        self.client.force_authenticate(self.librarian)

    def request_category(self, name="Art"):
        return self.client.post(f"{PANEL}category-requests/", {"name": name})

    def review(self, pk, action, user=None):
        self.client.force_authenticate(user or self.admin)
        return self.client.post(f"{PANEL}categories/{pk}/{action}/")

    def test_librarian_cannot_create_or_edit_directly(self):
        url = f"{PANEL}categories/"
        self.assertEqual(
            self.client.post(url, {"name": "X"}).status_code, 403)
        res = self.client.patch(f"{url}{self.math.pk}/", {"name": "X"})
        self.assertEqual(res.status_code, 403)

    def test_request_is_pending_until_approved(self):
        data = self.request_category().json()
        self.assertEqual(data["status"], "pending")
        public = self.client.get("/api/categories/").json()
        self.assertNotIn("Art", [c["name"] for c in public])
        self.assertEqual(
            self.review(data["id"], "approve", self.librarian).status_code, 403)
        self.assertEqual(
            self.review(data["id"], "approve").json()["status"], "approved")
        self.assertEqual(self.review(data["id"], "reject").status_code, 400)

    def test_rejected_name_can_be_requested_again(self):
        pk = self.request_category().json()["id"]
        self.review(pk, "reject")
        self.client.force_authenticate(self.librarian)
        again = self.request_category("art")
        self.assertEqual(again.status_code, 201)
        self.assertEqual(again.json()["id"], pk)
        self.assertEqual(self.request_category("Art").status_code, 400)

    def test_pending_category_cannot_be_selected(self):
        pk = self.request_category().json()["id"]
        res = self.client.post(
            f"{PANEL}resources/", {"title": "A", "categories": [pk]},
            format="json")
        self.assertEqual(res.status_code, 400)

    def test_a_book_can_have_many_categories(self):
        ids = [self.history.pk, self.math.pk]
        res = self.client.post(
            f"{PANEL}resources/", {"title": "A", "categories": ids},
            format="json")
        self.assertEqual(res.json()["categories"], ids)
        Resource.objects.update(status=Resource.Status.PUBLISHED,
                                access_type="public")
        for pk in ids:
            found = self.client.get(f"/api/resources/?category={pk}").json()
            self.assertEqual(titles(found["results"]), ["A"])
        both = self.client.get(
            f"/api/resources/?category={ids[0]},{ids[1]}").json()
        self.assertEqual(both["count"], 1)

    def test_published_book_keeps_at_least_one_category(self):
        book = make("B", category=self.history)
        res = self.client.put(
            f"{PANEL}resources/{book.pk}/category/", {"categories": []},
            format="json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(book.category, self.history)
