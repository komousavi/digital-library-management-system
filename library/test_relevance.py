"""Relevance sorting (ASB-15) and year range checks (ASB-22)."""
from rest_framework.test import APITestCase

from library.models import Publisher
from library.testing import make, titles

LIST = "/api/resources/"


class RelevanceTests(APITestCase):
    def test_exact_title_then_prefix_then_other(self):
        make("راهنمای تاریخ ایران")
        make("تاریخ")
        make("تاریخ ایران باستان")
        data = self.client.get(
            LIST, {"search": "تاریخ", "ordering": "relevance"}).json()
        self.assertEqual(titles(data["results"]),
                         ["تاریخ", "تاریخ ایران باستان", "راهنمای تاریخ ایران"])

    def test_all_given_parameters_must_match(self):
        make("Other", description="python python")
        make("Python guide")
        data = self.client.get(
            LIST, {"title": "python", "description": "python",
                   "ordering": "relevance"}).json()
        # only the book matching BOTH parameters is returned
        self.assertEqual(data["count"], 0)

    def test_publisher_counts(self):
        pub = Publisher.objects.create(name="نشر نو")
        a = make("کتاب الف")
        b = make("کتاب ب")
        b.publisher = pub
        b.save()
        data = self.client.get(
            LIST, {"title": "کتاب", "publisher": "نو",
                   "ordering": "relevance"}).json()
        self.assertEqual(titles(data["results"]), ["کتاب ب"])
        self.assertNotIn(a.title, titles(data["results"]))

    def test_without_text_it_is_newest_first(self):
        make("first")
        make("second")
        data = self.client.get(LIST, {"ordering": "relevance"}).json()
        self.assertEqual(titles(data["results"]), ["second", "first"])

    def test_unknown_ordering_still_400(self):
        self.assertEqual(
            self.client.get(LIST, {"ordering": "best"}).status_code, 400)


class YearRangeTests(APITestCase):
    def test_out_of_range_years_are_400(self):
        for params in ({"year_from": "5", "calendar": "gregorian"},
                       {"year_to": "9999", "calendar": "gregorian"},
                       {"year_from": "300", "calendar": "jalali"}):
            res = self.client.get(LIST, params)
            self.assertEqual(res.status_code, 400, params)

    def test_reversed_range_is_400(self):
        res = self.client.get(LIST, {"year_from": "1400", "year_to": "1390",
                                     "calendar": "jalali"})
        self.assertEqual(res.status_code, 400)
        self.assertIn("year_to", res.json())

    def test_valid_range_works(self):
        make("Old", publication_year=1380, publication_calendar="jalali")
        make("New", publication_year=1402, publication_calendar="jalali")
        res = self.client.get(LIST, {"year_from": "1390", "year_to": "1403",
                                     "calendar": "jalali"})
        self.assertEqual(titles(res.json()["results"]), ["New"])
