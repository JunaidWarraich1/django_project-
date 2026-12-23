from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Bookmark, Tag


class SearchTermInLinksTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("alice", password="T7#vq9!Lm2xR")
        tag = Tag.objects.create(name="پاکستان")
        for number in range(12):
            bookmark = Bookmark.objects.create(user=self.user, url=f"https://e.com/{number}", title=f"R&D #{number}")
            bookmark.tags.add(tag)

    def test_pagination_and_tab_links_keep_the_whole_search_term(self):
        self.client.force_login(self.user)
        for url in (reverse("feed"), reverse("my_bookmarks")):
            response = self.client.get(url, {"q": "R&D #"})
            self.assertContains(response, 'href="?page=2&q=R%26D%20%23')
            self.assertContains(response, 'hx-get="?page=2&q=R%26D%20%23')
            self.assertNotContains(response, "&q=R&amp;D")

    def test_previous_page_link_keeps_the_whole_search_term(self):
        response = self.client.get(reverse("feed"), {"q": "R&D #", "page": 2})
        self.assertContains(response, 'href="?page=1&q=R%26D%20%23')
        self.assertContains(response, 'hx-get="?page=1&q=R%26D%20%23')

    def test_tag_links_are_encoded(self):
        response = self.client.get(reverse("feed"))
        self.assertContains(response, "?tag=%D9%BE")

    def test_login_next_keeps_its_own_query_string(self):
        response = self.client.get(reverse("login"), {"next": "/my-bookmarks/?q=a&privacy=private"})
        self.assertContains(response, "?next=/my-bookmarks/%3Fq%3Da%26privacy%3Dprivate")
