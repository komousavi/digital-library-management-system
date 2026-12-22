"""Search, filters and sorting."""
import sqlite3
import unittest

from django.db import connection
from rest_framework.test import APITestCase

from library.models import Category, Resource
from library.search import normalize_text, persian_sort_key
from library.testing import make, make_researcher, make_user, titles

URL = "/api/resources/"


def found(client, **params):
    r = client.get(URL, params)
    assert r.status_code == 200, r.json()
    return titles(r.json()["results"])


class NormalizeTests(APITestCase):
    def test_arabic_letters_become_persian(self):
        self.assertEqual(normalize_text("كتاب علي"), normalize_text("کتاب علی"))

    def test_half_space_equals_space(self):
        self.assertEqual(normalize_text("نرم‌افزار"), normalize_text("نرم افزار"))

    def test_diacritics_and_tatweel_removed(self):
        self.assertEqual(normalize_text("كِتَابـ"), normalize_text("کتاب"))

    def test_alef_variants_and_case(self):
        self.assertEqual(normalize_text("آب"), normalize_text("اب"))
        self.assertEqual(normalize_text("Django"), "django")

    def test_persian_alphabet_order(self):
        names = ["یادداشت", "پایگاه", "بوف", "الف", "گل", "چای", "تاریخ"]
        self.assertEqual(sorted(names, key=persian_sort_key),
                         ["الف", "بوف", "پایگاه", "تاریخ", "چای", "گل", "یادداشت"])


class SearchTests(APITestCase):
    def setUp(self):
        make("مهندسی نرم‌افزار", authors="سامرویل", keywords="نرم‌افزار، مهندسی",
             description="مرجع درسی")
        make("بوف کور", authors="صادق هدایت", keywords="رمان",
             description="رمانی کوتاه")
        make("Clean Code", authors="Robert Martin", keywords="programming")

    def test_basic_search_matches_title(self):
        self.assertEqual(found(self.client, search="بوف"), ["بوف کور"])

    def test_basic_search_does_not_search_authors(self):
        self.assertEqual(found(self.client, search="هدایت"), [])

    def test_search_ignores_half_space_difference(self):
        self.assertEqual(found(self.client, search="نرم افزار"), ["مهندسی نرم‌افزار"])
        self.assertEqual(found(self.client, search="نرم‌افزار"), ["مهندسی نرم‌افزار"])

    def test_search_ignores_arabic_letter_variants(self):
        self.assertEqual(found(self.client, search="مهندسي"), ["مهندسی نرم‌افزار"])
        self.assertEqual(found(self.client, author="هدايت"), ["بوف کور"])

    def test_all_words_must_match_in_any_order(self):
        self.assertEqual(found(self.client, search="نرم‌افزار مهندسی"),
                         ["مهندسی نرم‌افزار"])
        self.assertEqual(found(self.client, search="بوف نرم‌افزار"), [])

    def test_latin_search_is_case_insensitive(self):
        self.assertEqual(found(self.client, search="clean CODE"), ["Clean Code"])

    def test_advanced_fields(self):
        self.assertEqual(found(self.client, author="سامرویل"), ["مهندسی نرم‌افزار"])
        self.assertEqual(found(self.client, keywords="رمان"), ["بوف کور"])
        self.assertEqual(found(self.client, description="کوتاه"), ["بوف کور"])
        self.assertEqual(found(self.client, title="code"), ["Clean Code"])

    def test_fields_combine_with_and(self):
        self.assertEqual(found(self.client, title="بوف", author="هدایت"), ["بوف کور"])
        self.assertEqual(found(self.client, title="بوف", author="سامرویل"), [])

    def test_search_and_title_can_be_used_together(self):
        self.assertEqual(found(self.client, search="بوف", title="کور"), ["بوف کور"])

    def test_special_characters_are_taken_literally(self):
        self.assertEqual(found(self.client, search="%"), [])
        self.assertEqual(found(self.client, search="_"), [])

    def test_empty_search_means_no_filter(self):
        self.assertEqual(len(found(self.client, search="   ")), 3)

    def test_too_long_search_term_is_400(self):
        r = self.client.get(URL, {"search": "a" * 101})
        self.assertEqual(r.status_code, 400)
        self.assertIn("search", r.json())

    def test_no_results_is_not_an_error(self):
        data = self.client.get(URL, {"search": "zzzz"}).json()
        self.assertEqual((data["count"], data["results"]), (0, []))

    def test_search_never_returns_hidden_books(self):
        make("بوف مخفی", status=Resource.Status.DRAFT)
        make("بوف پژوهشی", visibility=Resource.Visibility.RESEARCHER)
        self.assertEqual(found(self.client, search="بوف"), ["بوف کور"])
        user = make_user()
        make_researcher(user)
        self.client.force_authenticate(user)
        self.assertEqual(sorted(found(self.client, search="بوف")),
                         sorted(["بوف کور", "بوف پژوهشی"]))

    def test_count_follows_visibility(self):
        make("بوف پژوهشی", visibility=Resource.Visibility.RESEARCHER)
        self.assertEqual(self.client.get(URL, {"search": "بوف"}).json()["count"], 1)


class FilterTests(APITestCase):
    def setUp(self):
        self.lit = Category.objects.create(name="ادبیات")
        self.his = Category.objects.create(name="تاریخ")
        make("a", category=self.lit, language="fa", file_type="pdf",
             access_type=Resource.AccessType.PUBLIC)
        make("b", category=self.his, language="fa", file_type="epub",
             access_type=Resource.AccessType.SUBSCRIPTION)
        make("c", category=self.lit, language="en", file_type="pdf",
             access_type=Resource.AccessType.REGISTERED)

    def f(self, **p):
        return sorted(found(self.client, **p))

    def test_single_filters(self):
        self.assertEqual(self.f(category=self.lit.id), ["a", "c"])
        self.assertEqual(self.f(language="en"), ["c"])
        self.assertEqual(self.f(file_type="epub"), ["b"])
        self.assertEqual(self.f(access_type="subscription"), ["b"])

    def test_several_values_in_one_filter_are_or(self):
        self.assertEqual(self.f(category=f"{self.lit.id},{self.his.id}"), ["a", "b", "c"])
        self.assertEqual(self.f(language="fa,en"), ["a", "b", "c"])
        self.assertEqual(self.f(file_type="pdf,epub"), ["a", "b", "c"])

    def test_different_filters_are_and(self):
        self.assertEqual(self.f(category=self.lit.id, language="fa"), ["a"])
        self.assertEqual(self.f(file_type="pdf", access_type="registered"), ["c"])
        self.assertEqual(self.f(category=self.his.id, language="en"), [])

    def test_filters_work_with_search(self):
        self.assertEqual(self.f(search="a", file_type="pdf"), ["a"])

    def test_filter_values_are_case_insensitive(self):
        self.assertEqual(self.f(file_type="PDF", language="FA"), ["a"])

    def test_invalid_values_give_400_with_all_problems(self):
        r = self.client.get(URL, {"file_type": "docx", "access_type": "nope",
                                  "category": "x", "ordering": "random"})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(sorted(r.json()), ["access_type", "category",
                                            "file_type", "ordering"])

    def test_empty_values_are_400(self):
        for name in ("category", "language", "file_type", "access_type"):
            self.assertEqual(self.client.get(URL, {name: ""}).status_code, 400, name)

    def test_non_ascii_digits_in_category_are_400_not_500(self):
        self.assertEqual(self.client.get(URL, {"category": "²"}).status_code, 400)

    def test_filter_cannot_reveal_hidden_books(self):
        make("hidden", category=self.lit, visibility=Resource.Visibility.RESEARCHER)
        self.assertEqual(self.f(category=self.lit.id), ["a", "c"])


class OrderingTests(APITestCase):
    def test_newest_oldest(self):
        for t in "abc":
            make(t)
        self.assertEqual(found(self.client, ordering="newest"), ["c", "b", "a"])
        self.assertEqual(found(self.client, ordering="oldest"), ["a", "b", "c"])

    def test_title_ordering_follows_persian_alphabet(self):
        for t in ["یادداشت", "پایگاه داده", "بوف کور", "تاریخ", "گلستان", "الف"]:
            make(t)
        self.assertEqual(
            found(self.client, ordering="title"),
            ["الف", "بوف کور", "پایگاه داده", "تاریخ", "گلستان", "یادداشت"])
        self.assertEqual(
            found(self.client, ordering="-title"),
            ["یادداشت", "گلستان", "تاریخ", "پایگاه داده", "بوف کور", "الف"])

    def test_equal_titles_have_a_stable_order(self):
        for _ in range(3):
            make("same")
        ids = [i["id"] for i in self.client.get(URL, {"ordering": "title"}).json()["results"]]
        self.assertEqual(ids, sorted(ids))

    def test_ordering_is_kept_across_pages(self):
        for t in ["د", "الف", "ج", "ب", "ه"]:
            make(t)
        page1 = found(self.client, ordering="title", page_size=2)
        page2 = found(self.client, ordering="title", page_size=2, page=2)
        self.assertEqual(page1 + page2, ["الف", "ب", "ج", "د"][:4])

    def test_ordering_works_together_with_filters(self):
        make("ب", language="fa")
        make("الف", language="fa")
        make("ا", language="en")
        self.assertEqual(found(self.client, language="fa", ordering="title"),
                         ["الف", "ب"])


class SearchColumnTests(APITestCase):
    """The normalised copies that search runs on (see library/search.py)."""

    def test_columns_are_filled_on_create(self):
        r = make("كتاب الف", authors="هدايت", keywords="رمان، ادبيات",
                 description="يک توضیح")
        r.refresh_from_db()
        self.assertEqual(r.title_norm, "کتاب الف")
        self.assertEqual(r.authors_norm, "هدایت")
        self.assertEqual(r.keywords_norm, "رمان، ادبیات")
        self.assertEqual(r.description_norm, "یک توضیح")

    def test_columns_follow_edits(self):
        r = make("قدیمی")
        r.title = "جدید"
        r.save()
        self.assertEqual(found(self.client, search="جدید"), ["جدید"])
        self.assertEqual(found(self.client, search="قدیمی"), [])

    def test_partial_save_keeps_the_copy_in_step(self):
        r = make("قدیمی")
        r.title = "جدید"
        r.save(update_fields=["title"])
        r.refresh_from_db()
        self.assertEqual(r.title_norm, "جدید")

    def test_partial_save_of_other_fields_leaves_search_alone(self):
        r = make("کتاب")
        r.is_featured = True
        r.save(update_fields=["is_featured"])
        self.assertEqual(found(self.client, search="کتاب"), ["کتاب"])

    def test_rebuild_command_repairs_bulk_updates(self):
        from django.core.management import call_command
        r = make("قدیمی")
        Resource.objects.filter(pk=r.pk).update(title="جدید")  # skips save()
        self.assertEqual(found(self.client, search="جدید"), [])
        call_command("rebuild_search_fields")
        self.assertEqual(found(self.client, search="جدید"), ["جدید"])

    def test_search_sql_has_no_nested_functions(self):
        """Regression: the old query nested ~33 REPLACE() calls, which made
        some SQLite builds fail with 'parser stack overflow'."""
        from library.query import build_resource_queryset
        qs = build_resource_queryset(
            Resource.objects.all(),
            {"search": "نرم افزار", "author": "هدایت", "keywords": "رمان",
             "description": "کوتاه"})
        sql = str(qs.query).upper()
        self.assertNotIn("REPLACE(", sql)
        self.assertNotIn("LOWER(", sql)

    @unittest.skipUnless(
        connection.vendor == "sqlite" and hasattr(sqlite3, "SQLITE_LIMIT_EXPR_DEPTH"),
        "needs SQLite with adjustable expression depth (Python 3.11+)")
    def test_search_works_with_a_very_small_sql_depth_limit(self):
        make("مهندسی نرم‌افزار", authors="سامرویل", keywords="مهندسی",
             description="مرجع")
        connection.ensure_connection()
        raw = connection.connection
        old = raw.getlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH)
        raw.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 20)
        try:
            self.assertEqual(
                found(self.client, search="نرم افزار", author="سامرویل",
                      keywords="مهندسی", description="مرجع"),
                ["مهندسی نرم‌افزار"])
        finally:
            raw.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, old)
