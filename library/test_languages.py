"""GET /api/languages/ and how it works with the list filters."""
from rest_framework.test import APITestCase

from library.models import Resource
from library.testing import make, make_researcher, make_user, titles

URL = "/api/languages/"
LIST = "/api/resources/"


class LanguageListTests(APITestCase):
    def test_empty_database_gives_empty_list(self):
        res = self.client.get(URL)
        self.assertEqual((res.status_code, res.json()), (200, []))

    def test_distinct_sorted_no_empty_values(self):
        make("a", language="fa")
        make("b", language="fa")
        make("c", language="en")
        make("d", language="")
        make("e", language=" AR ")
        self.assertEqual(self.client.get(URL).json(), ["ar", "en", "fa"])

    def test_new_language_appears_by_itself(self):
        make("a", language="fa")
        self.assertEqual(self.client.get(URL).json(), ["fa"])
        make("b", language="de")
        self.assertEqual(self.client.get(URL).json(), ["de", "fa"])

    def test_hidden_books_do_not_reveal_their_language(self):
        make("draft", language="ru", status=Resource.Status.DRAFT)
        make("research", language="tr", visibility="researcher")
        make("open", language="fa")
        self.assertEqual(self.client.get(URL).json(), ["fa"])
        user = make_user("res")
        make_researcher(user)
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get(URL).json(), ["fa", "tr"])

    def test_every_listed_language_works_as_filter(self):
        make("a", language="fa")
        make("b", language="en")
        for code in self.client.get(URL).json():
            res = self.client.get(LIST, {"language": code})
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["count"], 1)

    def test_only_get_is_allowed_and_bad_token_is_401(self):
        self.assertEqual(self.client.post(URL).status_code, 405)
        self.assertEqual(self.client.get(
            URL, HTTP_AUTHORIZATION="Bearer nonsense").status_code, 401)


class FilterCombinationTests(APITestCase):
    """What the frontend asked to have confirmed (contract 4.6)."""

    def setUp(self):
        make("A", language="fa", file_type="pdf", access_type="public",
             publication_year=1390, publication_calendar="jalali")
        make("B", language="fa", file_type="epub", access_type="registered",
             publication_year=2015, publication_calendar="gregorian")
        make("C", language="en", file_type="pdf", access_type="subscription",
             publication_year=1400, publication_calendar="jalali")
        make("D", language="en", file_type="epub", access_type="public")

    def get(self, **params):
        return self.client.get(LIST, params).json()

    def test_different_filters_are_and(self):
        self.assertEqual(titles(self.get(language="fa", file_type="pdf")
                                ["results"]), ["A"])

    def test_values_inside_one_filter_are_or(self):
        data = self.get(file_type="pdf,epub", access_type="public,registered")
        self.assertEqual(sorted(titles(data["results"])), ["A", "B", "D"])

    def test_year_range_uses_the_given_calendar(self):
        # 1390 jalali = 2011, 1393 = 2014, 2015 gregorian, 1400 jalali = 2021
        data = self.get(year_from="1390", year_to="1393", calendar="jalali")
        self.assertEqual(titles(data["results"]), ["A"])
        data = self.get(year_from="2012", year_to="2021", calendar="gregorian")
        self.assertEqual(sorted(titles(data["results"])), ["B", "C"])

    def test_count_and_pages_follow_the_filters(self):
        data = self.get(file_type="pdf,epub", page_size="2")
        self.assertEqual(data["count"], 4)
        self.assertEqual(len(data["results"]), 2)
        self.assertIsNotNone(data["next"])
        data = self.get(language="en", page_size="1", page="2")
        self.assertEqual(data["count"], 2)
        self.assertEqual(len(data["results"]), 1)
        self.assertIsNone(data["next"])
