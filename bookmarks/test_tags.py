from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .importer import parse_and_import_bookmarks
from .models import Bookmark, Tag


class TagNameTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password="T7#vq9!Lm2xR")
        self.client.force_login(self.user)

    def add(self, url, tags):
        return self.client.post(reverse("bookmark_create"), {"url": url, "title": "t", "tags_input": tags})

    def names(self, url):
        return [tag.name for tag in Bookmark.objects.get(url=url).tags.all()]

    def test_long_tags_with_the_same_start_do_not_crash(self):
        self.add("https://e.com/1", "!" * 50 + "abc")
        response = self.add("https://e.com/2", "!" * 50 + "def")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Bookmark.objects.count(), 2)

    def test_c_cpp_csharp_and_urdu_are_different_tags(self):
        for number, name in enumerate(["C", "C++", "C#", "پاکستان"]):
            self.add(f"https://e.com/{number}", name)
            self.assertEqual(self.names(f"https://e.com/{number}"), [name])

    def test_leading_hash_sign_is_dropped(self):
        self.add("https://e.com/h", "#python")
        self.assertEqual(self.names("https://e.com/h"), ["python"])

    def test_old_tag_with_an_old_slug_is_reused_not_duplicated(self):
        Tag.objects.create(name="C++", slug="c")
        self.assertEqual(self.add("https://e.com/old", "C++").status_code, 302)
        parse_and_import_bookmarks('<DL><DT><A HREF="https://e.com/imp" TAGS="C++">x</A></DL>', self.user)
        self.assertEqual(Tag.objects.count(), 1)

    def test_slug_never_exceeds_the_column_size(self):
        self.add("https://e.com/plus", "+" * 49 + "a")
        self.assertLessEqual(len(Tag.objects.get().slug), 50)

    def test_browser_top_folders_are_not_tags(self):
        html = '<DL><DT><H3>Bookmarks bar</H3><DL><DT><A HREF="https://e.com/bar">x</A></DL></DL>'
        parse_and_import_bookmarks(html, self.user)
        self.assertEqual(self.names("https://e.com/bar"), [])
