"""Resource list contract (RL-02 to RL-09)."""
from rest_framework.test import APITestCase

from accounts.models import User
from library.models import Category, Resource
from library.testing import make, titles

LIST = "/api/resources/"


class ResourceListContractTests(APITestCase):
    def setUp(self):
        self.history = Category.objects.create(name="History")
        self.book = make("Book", category=self.history, file_type="pdf")
        make("Draft", status=Resource.Status.DRAFT)

    def test_card_fields_and_page_shape(self):
        data = self.client.get(LIST).json()
        self.assertEqual(set(data), {"count", "next", "previous", "results"})
        self.assertEqual(titles(data["results"]), ["Book"])
        card = data["results"][0]
        self.assertEqual(card["file_type"], "pdf")
        self.assertEqual(card["category"], "History")
        self.assertNotIn("status", card)

    def test_detail_hides_unpublished_books(self):
        draft = Resource.objects.get(title="Draft")
        self.assertEqual(
            self.client.get(f"{LIST}{self.book.pk}/").status_code, 200)
        self.assertEqual(
            self.client.get(f"{LIST}{draft.pk}/").status_code, 404)

    def test_bad_category_is_400_not_500(self):
        self.client.force_authenticate(
            User.objects.create_user("lib", role=User.Role.LIBRARIAN))
        for url in (LIST, "/api/panel/resources/"):
            for value in ("abc", "-1", "9" * 25, ""):
                res = self.client.get(url, {"category": value})
                self.assertEqual(res.status_code, 400, (url, value))
                self.assertIn("category", res.json())
