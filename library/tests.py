"""Home, categories and resource list (visibility rules)."""
from rest_framework.test import APITestCase

from .models import Category, Resource
from .testing import make, make_researcher, make_user, titles

HOME = "/api/home/"


class HomeApiTests(APITestCase):
    def test_guest_can_open_home(self):
        self.assertEqual(self.client.get(HOME).status_code, 200)

    def test_empty_database_returns_empty_lists(self):
        self.assertEqual(self.client.get(HOME).json(),
                         {"categories": [], "featured": [], "latest": []})

    def test_guest_sees_published_books_of_every_access_type(self):
        # Everyone sees every public book, even if reading needs a subscription
        make("free")
        make("members", access_type=Resource.AccessType.REGISTERED)
        make("paid", access_type=Resource.AccessType.SUBSCRIPTION)
        self.assertEqual(
            sorted(titles(self.client.get(HOME).json()["latest"])),
            ["free", "members", "paid"])

    def test_draft_and_archived_are_hidden(self):
        make("draft", status=Resource.Status.DRAFT)
        make("old", status=Resource.Status.ARCHIVED)
        self.assertEqual(self.client.get(HOME).json()["latest"], [])

    def test_researcher_only_book_hidden_from_guest_and_member(self):
        make("research", visibility=Resource.Visibility.RESEARCHER)
        self.assertEqual(self.client.get(HOME).json()["latest"], [])
        self.client.force_authenticate(make_user())
        self.assertEqual(self.client.get(HOME).json()["latest"], [])

    def test_researcher_sees_researcher_only_book(self):
        make("research", visibility=Resource.Visibility.RESEARCHER)
        user = make_user()
        make_researcher(user)
        self.client.force_authenticate(user)
        self.assertEqual(titles(self.client.get(HOME).json()["latest"]), ["research"])

    def test_featured_only_has_featured_and_latest_is_newest_first(self):
        make("a")
        make("b", is_featured=True)
        make("c")
        data = self.client.get(HOME).json()
        self.assertEqual(titles(data["featured"]), ["b"])
        self.assertEqual(titles(data["latest"]), ["c", "b", "a"])

    def test_lists_are_limited_to_ten(self):
        for i in range(12):
            make(f"book{i}", is_featured=True)
        data = self.client.get(HOME).json()
        self.assertEqual(len(data["latest"]), 10)
        self.assertEqual(len(data["featured"]), 10)

    def test_card_has_no_internal_fields(self):
        make("x")
        item = self.client.get(HOME).json()["latest"][0]
        for hidden in ("status", "visibility", "description", "created_at"):
            self.assertNotIn(hidden, item)
        self.assertIn("access_type", item)
        self.assertIn("file_type", item)

    def test_invalid_token_is_rejected_even_on_public_endpoint(self):
        r = self.client.get(HOME, HTTP_AUTHORIZATION="Bearer not-a-real-token")
        self.assertEqual(r.status_code, 401)

    def test_post_is_not_allowed(self):
        self.assertEqual(self.client.post(HOME, {}).status_code, 405)


class CategoryTests(APITestCase):
    URL = "/api/categories/"

    def test_guest_can_list_alphabetically_with_color(self):
        Category.objects.create(name="History", color="#112233")
        Category.objects.create(name="Art")
        data = self.client.get(self.URL).json()
        self.assertEqual([c["name"] for c in data], ["Art", "History"])
        self.assertEqual(data[1]["color"], "#112233")
        self.assertEqual(data[0]["color"], "#B6C79E")   # default

    def test_empty_list(self):
        self.assertEqual(self.client.get(self.URL).json(), [])

    def test_home_categories_have_color(self):
        Category.objects.create(name="Art", color="#112233")
        cats = self.client.get(HOME).json()["categories"]
        self.assertEqual(cats[0]["color"], "#112233")

    def test_category_with_only_researcher_books_is_hidden_from_guest(self):
        secret = Category.objects.create(name="Secret research")
        Category.objects.create(name="Empty but new")
        make("r", category=secret, visibility=Resource.Visibility.RESEARCHER)
        names = [c["name"] for c in self.client.get(self.URL).json()]
        self.assertEqual(names, ["Empty but new"])

    def test_researcher_sees_the_research_category(self):
        secret = Category.objects.create(name="Secret research")
        make("r", category=secret, visibility=Resource.Visibility.RESEARCHER)
        user = make_user()
        make_researcher(user)
        self.client.force_authenticate(user)
        names = [c["name"] for c in self.client.get(self.URL).json()]
        self.assertEqual(names, ["Secret research"])

    def test_invalid_color_is_rejected(self):
        from django.core.exceptions import ValidationError
        for bad in ("red", "B6C79E", "#B6C7", "#GGGGGG", "#B6C79E0"):
            with self.assertRaises(ValidationError, msg=bad):
                Category(name="x" + bad, color=bad).full_clean()


class ResourceListTests(APITestCase):
    URL = "/api/resources/"

    def test_guest_can_list(self):
        make("a")
        data = self.client.get(self.URL).json()
        self.assertEqual((data["count"], titles(data["results"])), (1, ["a"]))

    def test_empty_list_is_ok(self):
        data = self.client.get(self.URL).json()
        self.assertEqual(
            data, {"count": 0, "next": None, "previous": None, "results": []})

    def test_count_does_not_leak_hidden_books(self):
        make("ok")
        make("draft", status=Resource.Status.DRAFT)
        make("r", visibility=Resource.Visibility.RESEARCHER)
        self.assertEqual(self.client.get(self.URL).json()["count"], 1)

    def test_pagination(self):
        for i in range(5):
            make(f"book{i}")
        data = self.client.get(self.URL, {"page_size": 2}).json()
        self.assertEqual((data["count"], len(data["results"])), (5, 2))
        self.assertIsNotNone(data["next"])
        last = self.client.get(self.URL, {"page_size": 2, "page": 3}).json()
        self.assertEqual(len(last["results"]), 1)

    def test_page_out_of_range_returns_404(self):
        make("one")
        self.assertEqual(self.client.get(self.URL, {"page": 99}).status_code, 404)

    def test_default_order_is_newest_first(self):
        for t in "abc":
            make(t)
        self.assertEqual(
            titles(self.client.get(self.URL).json()["results"]), ["c", "b", "a"])

    def test_bad_category_value_returns_400(self):
        r = self.client.get(self.URL, {"category": "abc"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("category", r.json())

    def test_unknown_category_returns_empty_results(self):
        make("x")
        self.assertEqual(
            self.client.get(self.URL, {"category": 9999}).json()["results"], [])
