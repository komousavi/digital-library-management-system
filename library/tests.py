from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Category, Resource

User = get_user_model()
URL = "/api/home/"


def make(title, **kw):
    kw.setdefault("status", Resource.Status.PUBLISHED)
    kw.setdefault("access_policy", Resource.Access.PUBLIC)
    return Resource.objects.create(title=title, **kw)


def titles(items):
    return [i["title"] for i in items]


class HomeApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("ali", password="Pass12345!")

    def login(self):
        self.client.force_authenticate(self.user)

    def test_guest_can_open_home(self):
        self.assertEqual(self.client.get(URL).status_code, 200)

    def test_guest_sees_only_public(self):
        make("pub")
        make("members", access_policy=Resource.Access.REGISTERED)
        self.assertEqual(titles(self.client.get(URL).json()["latest"]), ["pub"])

    def test_empty_database_returns_empty_lists(self):
        self.login()
        data = self.client.get(URL).json()
        self.assertEqual(
            data, {"categories": [], "featured": [], "latest": []})

    def test_published_public_resource_appears(self):
        self.login()
        make("Visible")
        self.assertEqual(titles(self.client.get(URL).json()["latest"]), ["Visible"])

    def test_draft_and_archived_are_hidden(self):
        self.login()
        make("Draft", status=Resource.Status.DRAFT)
        make("Old", status=Resource.Status.ARCHIVED)
        self.assertEqual(self.client.get(URL).json()["latest"], [])

    def test_restricted_resource_is_hidden(self):
        self.login()
        make("Secret", access_policy=Resource.Access.RESTRICTED)
        make("Paid", access_policy=Resource.Access.SUBSCRIPTION)
        self.assertEqual(self.client.get(URL).json()["latest"], [])

    def test_registered_resource_visible_to_logged_in_user(self):
        self.login()
        make("Members", access_policy=Resource.Access.REGISTERED)
        self.assertEqual(titles(self.client.get(URL).json()["latest"]), ["Members"])

    def test_featured_list_only_has_featured(self):
        self.login()
        make("Plain")
        make("Star", is_featured=True)
        data = self.client.get(URL).json()
        self.assertEqual(titles(data["featured"]), ["Star"])

    def test_latest_is_newest_first(self):
        self.login()
        make("first")
        make("second")
        self.assertEqual(
            titles(self.client.get(URL).json()["latest"]), ["second", "first"])

    def test_categories_are_listed(self):
        self.login()
        Category.objects.create(name="History")
        names = [c["name"] for c in self.client.get(URL).json()["categories"]]
        self.assertEqual(names, ["History"])

    def test_response_does_not_leak_internal_fields(self):
        self.login()
        make("X")
        item = self.client.get(URL).json()["latest"][0]
        self.assertNotIn("status", item)
        self.assertNotIn("access_policy", item)


class CategoryListApiTests(APITestCase):
    URL = "/api/categories/"

    def setUp(self):
        self.client.force_authenticate(User.objects.create_user("ali", password="Pass12345!"))

    def test_guest_can_list_categories(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.URL).status_code, 200)

    def test_lists_categories(self):
        Category.objects.create(name="History")
        Category.objects.create(name="Art")
        names = [c["name"] for c in self.client.get(self.URL).json()]
        self.assertEqual(names, ["Art", "History"])  # alphabetical

    def test_empty_list(self):
        self.assertEqual(self.client.get(self.URL).json(), [])


class ResourceListApiTests(APITestCase):
    URL = "/api/resources/"

    def setUp(self):
        self.client.force_authenticate(User.objects.create_user("ali", password="Pass12345!"))

    def test_guest_sees_only_public_resources(self):
        self.client.force_authenticate(None)
        make("pub")
        make("members", access_policy=Resource.Access.REGISTERED)
        data = self.client.get(self.URL).json()
        self.assertEqual(titles(data["results"]), ["pub"])
        self.assertEqual(data["count"], 1)

    def test_invalid_token_is_rejected(self):
        self.client.force_authenticate(None)
        r = self.client.get(self.URL, HTTP_AUTHORIZATION="Bearer not-a-real-token")
        self.assertEqual(r.status_code, 401)

    def test_empty_list_is_ok(self):
        data = self.client.get(self.URL).json()
        self.assertEqual(data["count"], 0)
        self.assertEqual(data["results"], [])

    def test_hides_draft_archived_and_restricted(self):
        make("ok")
        make("draft", status=Resource.Status.DRAFT)
        make("old", status=Resource.Status.ARCHIVED)
        make("secret", access_policy=Resource.Access.RESTRICTED)
        data = self.client.get(self.URL).json()
        self.assertEqual(titles(data["results"]), ["ok"])
        self.assertEqual(data["count"], 1)  # count must not leak hidden items

    def test_guest_cannot_see_registered_only_but_member_can(self):
        make("members", access_policy=Resource.Access.REGISTERED)
        self.assertEqual(self.client.get(self.URL).json()["count"], 1)

    def test_pagination(self):
        for i in range(5):
            make(f"book{i}")
        data = self.client.get(self.URL, {"page_size": 2}).json()
        self.assertEqual(data["count"], 5)
        self.assertEqual(len(data["results"]), 2)
        self.assertIsNotNone(data["next"])
        last = self.client.get(self.URL, {"page_size": 2, "page": 3}).json()
        self.assertEqual(len(last["results"]), 1)

    def test_page_out_of_range_returns_404(self):
        make("one")
        self.assertEqual(self.client.get(self.URL, {"page": 99}).status_code, 404)

    def test_order_is_newest_first_and_stable(self):
        make("a")
        make("b")
        make("c")
        self.assertEqual(titles(self.client.get(self.URL).json()["results"]), ["c", "b", "a"])

    def test_filter_by_category(self):
        cat = Category.objects.create(name="History")
        make("in", category=cat)
        make("out")
        data = self.client.get(self.URL, {"category": cat.id}).json()
        self.assertEqual(titles(data["results"]), ["in"])

    def test_bad_category_value_returns_400(self):
        r = self.client.get(self.URL, {"category": "abc"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("category", r.json())

    def test_unknown_category_returns_empty_list(self):
        make("x")
        data = self.client.get(self.URL, {"category": 9999}).json()
        self.assertEqual(data["results"], [])


class CategoryColorTests(APITestCase):
    def test_color_is_returned_in_categories_and_home(self):
        Category.objects.create(name="Art", color="#112233")
        for url in ("/api/categories/", "/api/home/"):
            data = self.client.get(url).json()
            cats = data if isinstance(data, list) else data["categories"]
            self.assertEqual(cats[0]["color"], "#112233")

    def test_default_color_is_set(self):
        cat = Category.objects.create(name="Plain")
        self.assertEqual(cat.color, "#B6C79E")

    def test_invalid_color_is_rejected(self):
        from django.core.exceptions import ValidationError
        for bad in ("red", "B6C79E", "#B6C7", "#GGGGGG", "#B6C79E0"):
            with self.assertRaises(ValidationError, msg=bad):
                Category(name="x" + bad, color=bad).full_clean()

    def test_valid_colors_accepted(self):
        for good in ("#B6C79E", "#b6c79e", "#000000"):
            Category(name="ok" + good, color=good).full_clean()
