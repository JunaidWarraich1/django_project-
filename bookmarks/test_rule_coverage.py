from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .importer import parse_and_import_bookmarks
from .models import Bookmark
from .templatetags.bookmark_filters import highlight

User = get_user_model()


class MyBookmarksShowsOnlyYourOwnTests(TestCase):
    def test_other_users_bookmarks_never_appear_in_my_bookmarks(self):
        alice = User.objects.create_user("alice", password="T7#vq9!Lm2xR")
        bob = User.objects.create_user("bob", password="T7#vq9!Lm2xR")
        Bookmark.objects.create(user=alice, url="https://a.example/1", title="Alice own link")
        Bookmark.objects.create(user=bob, url="https://b.example/1", title="Bob public link", is_private=False)
        Bookmark.objects.create(user=bob, url="https://b.example/2", title="Bob secret link", is_private=True)
        self.client.force_login(alice)

        response = self.client.get(reverse("my_bookmarks"))

        self.assertContains(response, "Alice own link")
        self.assertNotContains(response, "Bob public link")
        self.assertNotContains(response, "Bob secret link")


class PrivacyToggleNeedsPostTests(TestCase):
    def test_get_request_cannot_change_privacy(self):
        user = User.objects.create_user("carol", password="T7#vq9!Lm2xR")
        bookmark = Bookmark.objects.create(user=user, url="https://c.example", title="C", is_private=False)
        self.client.force_login(user)

        response = self.client.get(reverse("bookmark_toggle_privacy", args=[bookmark.pk]))

        self.assertEqual(response.status_code, 405)
        bookmark.refresh_from_db()
        self.assertFalse(bookmark.is_private)


class ImportAcceptsOnlyWebLinksTests(TestCase):
    def test_javascript_ftp_data_and_file_links_are_skipped(self):
        user = User.objects.create_user("dave", password="T7#vq9!Lm2xR")
        html = (
            "<DL>"
            '<DT><A HREF="javascript:alert(1)">js</A>'
            '<DT><A HREF="ftp://files.example/x">ftp</A>'
            '<DT><A HREF="data:text/html;base64,PHNjcmlwdD4=">data</A>'
            '<DT><A HREF="file:///etc/passwd">file</A>'
            '<DT><A HREF="https://ok.example/page">ok</A>'
            "</DL>"
        )

        result = parse_and_import_bookmarks(html, user)

        self.assertEqual(result, {"created": 1, "skipped": 4})
        self.assertEqual(list(Bookmark.objects.values_list("url", flat=True)), ["https://ok.example/page"])


class ImportNeedsLinksTests(TestCase):
    def test_a_file_without_links_shows_an_error(self):
        user = User.objects.create_user("erin", password="T7#vq9!Lm2xR")
        self.client.force_login(user)
        upload = SimpleUploadedFile("photo.html", b"\x89PNG not bookmarks")

        response = self.client.post(reverse("import_bookmarks"), {"html_file": upload}, follow=True)

        self.assertContains(response, "No bookmarks were found")


class HighlightEscapesAllTextTests(TestCase):
    def test_html_before_and_after_the_match_is_escaped(self):
        text = "<script>one()</script> match <img src=x onerror=two()>"

        result = str(highlight(text, "match"))

        self.assertNotIn("<script>", result)
        self.assertNotIn("<img", result)
        self.assertIn("&lt;script&gt;", result)
        self.assertIn("&lt;img", result)
        self.assertIn("<mark", result)
