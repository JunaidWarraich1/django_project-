from unittest import mock

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from .forms import BookmarkForm
from .importer import parse_and_import_bookmarks
from .models import Bookmark, Tag
from .tags import MAX_TAGS_PER_BOOKMARK, clean_tag_names


def make_user(name="importer"):
    return User.objects.create_user(name, password="Zx9!kLm2pQ7")


def export_with_tags(tags_attribute, url="https://example.com/a"):
    return f'<DL><DT><A HREF="{url}" TAGS="{tags_attribute}">Title</A></DL>'


class CleanTagNamesTests(TestCase):
    def test_trims_and_removes_duplicates_ignoring_case(self):
        result = clean_tag_names(["Python", " python ", "PYTHON", "web dev", "Web-Dev"])
        self.assertEqual(result, [("python", "Python"), ("web-dev", "web dev")])

    def test_drops_blank_and_symbol_only_names(self):
        self.assertEqual(clean_tag_names(["", "   ", "!!!", "ok"]), [("ok", "ok")])

    def test_stops_at_the_limit(self):
        names = [f"tag{i}" for i in range(500)]
        self.assertEqual(len(clean_tag_names(names, 3)), 3)

    def test_zero_limit_returns_nothing(self):
        self.assertEqual(clean_tag_names(["a", "b"], 0), [])

    def test_long_names_are_cut_to_the_column_size(self):
        ((slug, name),) = clean_tag_names(["a" * 80])
        self.assertEqual((len(slug), len(name)), (50, 50))


class ImportTagLimitTests(TestCase):
    def test_one_bookmark_with_thousands_of_tags_keeps_only_the_limit(self):
        user = make_user()
        html = export_with_tags(",".join(f"tag{i}" for i in range(5000)))
        result = parse_and_import_bookmarks(html, user)
        self.assertEqual(result["created"], 1)
        self.assertEqual(Bookmark.objects.get(user=user).tags.count(), MAX_TAGS_PER_BOOKMARK)
        self.assertEqual(Tag.objects.count(), MAX_TAGS_PER_BOOKMARK)

    def test_database_work_stays_small_however_many_tags_the_file_lists(self):
        user = make_user()
        html = export_with_tags(",".join(f"tag{i}" for i in range(5000)))
        with CaptureQueriesContext(connection) as queries:
            parse_and_import_bookmarks(html, user)
        # 1 duplicate check + 1 bookmark + at most 10 tag lookups/creates + 1 link query
        # (plus savepoints). With no limit this was over 10000 queries.
        self.assertLess(len(queries), 60)

    def test_repeated_and_differently_cased_tags_become_one_tag(self):
        user = make_user()
        parse_and_import_bookmarks(export_with_tags("Python, python, PYTHON, , Python "), user)
        self.assertEqual(list(Tag.objects.values_list("slug", flat=True)), ["python"])
        self.assertEqual(Bookmark.objects.get(user=user).tags.count(), 1)

    def test_a_tag_shared_by_many_bookmarks_is_looked_up_once(self):
        user = make_user()
        links = "".join(f'<DT><A HREF="https://example.com/{i}" TAGS="shared">Link {i}</A>' for i in range(20))
        with mock.patch.object(Tag.objects, "get_or_create", wraps=Tag.objects.get_or_create) as spy:
            parse_and_import_bookmarks(f"<DL>{links}</DL>", user)
        self.assertEqual(spy.call_count, 1)
        self.assertEqual(Tag.objects.get(slug="shared").bookmarks.count(), 20)

    def test_import_wide_limit_stops_attaching_tags(self):
        user = make_user()
        links = "".join(f'<DT><A HREF="https://example.com/{i}" TAGS="a{i},b{i},c{i}">Link {i}</A>' for i in range(4))
        with mock.patch("bookmarks.importer.MAX_TAGS_PER_IMPORT", 5):
            result = parse_and_import_bookmarks(f"<DL>{links}</DL>", user)
        self.assertEqual(result["created"], 4)  # every bookmark is still imported
        attached = sum(b.tags.count() for b in Bookmark.objects.filter(user=user))
        self.assertEqual(attached, 5)

    def test_folder_name_tag_is_kept_even_when_the_bookmark_has_many_tags(self):
        user = make_user()
        many = ",".join(f"tag{i}" for i in range(50))
        html = f'<DL><DT><H3>Recipes</H3><DL><DT><A HREF="https://example.com/r" TAGS="{many}">R</A></DL></DL>'
        parse_and_import_bookmarks(html, user)
        slugs = set(Bookmark.objects.get(user=user).tags.values_list("slug", flat=True))
        self.assertIn("recipes", slugs)
        self.assertEqual(len(slugs), MAX_TAGS_PER_BOOKMARK)


class BookmarkFormTagLimitTests(TestCase):
    def test_form_rejects_more_distinct_tags_than_the_limit(self):
        data = {
            "url": "https://example.com/x",
            "title": "X",
            "tags_input": ",".join(f"t{i}" for i in range(MAX_TAGS_PER_BOOKMARK + 1)),
        }
        form = BookmarkForm(data)
        self.assertFalse(form.is_valid())
        self.assertIn("tags_input", form.errors)

    def test_form_accepts_exactly_the_limit_and_ignores_repeats(self):
        names = [f"t{i}" for i in range(MAX_TAGS_PER_BOOKMARK)]
        data = {"url": "https://example.com/x", "title": "X", "tags_input": ",".join(names + ["T0", "t1"])}
        form = BookmarkForm(data)
        self.assertTrue(form.is_valid(), form.errors)
        bookmark = form.save(user=make_user("formuser"))
        self.assertEqual(bookmark.tags.count(), MAX_TAGS_PER_BOOKMARK)


class ImportPrivacyDefaultTests(TestCase):
    def setUp(self):
        self.user = make_user("bob")
        self.client.force_login(self.user)
        self.html = b'<DL><DT><A HREF="https://example.com/p">P</A></DL>'

    def upload(self, **extra):
        file = SimpleUploadedFile("bookmarks.html", self.html, content_type="text/html")
        return self.client.post(reverse("import_bookmarks"), {"html_file": file, **extra})

    def test_import_page_shows_the_private_box_ticked(self):
        response = self.client.get(reverse("import_bookmarks"))
        self.assertTrue(response.context["form"].fields["is_private"].initial)
        self.assertContains(response, 'id="id_is_private" checked')

    def test_importer_function_defaults_to_private(self):
        parse_and_import_bookmarks(self.html.decode(), self.user)
        self.assertTrue(Bookmark.objects.get(user=self.user).is_private)

    def test_upload_with_the_box_ticked_is_private(self):
        self.upload(is_private="on")
        self.assertTrue(Bookmark.objects.get(user=self.user).is_private)

    def test_upload_with_the_box_unticked_is_public(self):
        self.upload()  # an unticked checkbox is simply not sent by the browser
        self.assertFalse(Bookmark.objects.get(user=self.user).is_private)

    def test_private_import_stays_out_of_the_public_feed(self):
        self.upload(is_private="on")
        self.client.logout()
        response = self.client.get(reverse("feed"))
        self.assertNotContains(response, "example.com/p")
