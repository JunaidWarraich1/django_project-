from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class AddButtonOnlyWhereItWorksTests(TestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_user("alice", password="T7#vq9!Lm2xR"))
        User.objects.create_user("bob", password="T7#vq9!Lm2xR")

    def test_add_form_is_on_feed_and_my_bookmarks(self):
        for name in ("feed", "my_bookmarks"):
            self.assertContains(self.client.get(reverse(name)), 'id="new-bookmark-modal"')

    def test_add_form_is_not_on_import_or_profile_pages(self):
        for url in (reverse("import_bookmarks"), reverse("user_profile", args=["bob"])):
            response = self.client.get(url)
            self.assertNotContains(response, 'id="new-bookmark-modal"')
            self.assertNotContains(response, "Add Bookmark</span>")
