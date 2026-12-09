from django.contrib.auth.models import User
from django.test import TestCase

from .importer import parse_and_import_bookmarks
from .models import Bookmark


class OddInputTests(TestCase):
    """Odd input must never crash a page (HTTP 500), on SQLite or on PostgreSQL."""

    def test_search_and_tag_with_nul_character_do_not_crash(self):
        for url in ["/?q=%00", "/?tag=%00", "/u/%00/", "/u/someone/?tag=%00"]:
            with self.subTest(url=url):
                self.assertIn(self.client.get(url).status_code, (200, 404))

    def test_import_skips_a_url_that_is_too_long_for_the_database(self):
        user = User.objects.create_user("importer", password="Zx9!kLm2pQ7")
        html = (
            '<DL><DT><A HREF="https://example.com/ok">ok</A>'
            '<DT><A HREF="https://example.com/' + "a" * 2100 + '">too long</A></DL>'
        )
        result = parse_and_import_bookmarks(html, user)
        self.assertEqual(result, {"created": 1, "skipped": 1})
        self.assertEqual(Bookmark.objects.filter(user=user).count(), 1)

    def test_import_ignores_nul_characters_in_the_file(self):
        user = User.objects.create_user("importer2", password="Zx9!kLm2pQ7")
        html = '<DL><DT><A HREF="https://example.com/x">bad\x00title</A></DL>'
        result = parse_and_import_bookmarks(html, user)
        self.assertEqual(result["created"], 1)
