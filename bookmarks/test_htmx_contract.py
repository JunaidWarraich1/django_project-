from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class HtmxContractTests(TestCase):
    """Server-side promises that the browser relies on."""

    def setUp(self):
        self.user = User.objects.create_user("alice", password="T7#vq9!Lm2xR")
        self.client.force_login(self.user)

    def test_invalid_htmx_create_retargets_the_form(self):
        response = self.client.post(
            reverse("bookmark_create"),
            {"url": "https://example.com", "title": "x" * 301},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response["HX-Retarget"], "#new-bookmark-form")
        self.assertEqual(response["HX-Reswap"], "outerHTML")
        self.assertContains(response, 'id="new-bookmark-form"', status_code=400)
        self.assertContains(response, "text-red-400", status_code=400)

    def test_page_modal_form_has_the_id_htmx_retargets(self):
        response = self.client.get(reverse("feed"))
        self.assertContains(response, 'id="new-bookmark-form"')
class ImportPageTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("bob", password="T7#vq9!Lm2xR")
        self.client.force_login(self.user)

    def test_limits_text_appears(self):
        response = self.client.get(reverse("import_bookmarks"))
        self.assertContains(
            response,
            "Limits: up to 2 MB per file, 1000 bookmarks per import and 10 tags per bookmark",
        )

    def test_unexpected_error_is_not_shown(self):
        upload = SimpleUploadedFile(
            "bookmarks.html", b"<html></html>", content_type="text/html"
        )
        with patch(
            "bookmarks.views.parse_and_import_bookmarks",
            side_effect=RuntimeError("secret-internal-detail"),
        ):
            response = self.client.post(
                reverse("import_bookmarks"), {"html_file": upload}
            )
        self.assertNotContains(response, "secret-internal-detail")
        self.assertContains(response, "Could not read that file.")

class HistoryRestoreTests(TestCase):
    def test_history_restore_gets_the_full_page(self):
        User.objects.create_user("zed", password="T7#vq9!Lm2xR")
        self.client.force_login(User.objects.get(username="zed"))
        for url in ("/", "/my-bookmarks/", "/u/zed/"):
            response = self.client.get(url, HTTP_HX_REQUEST="true", HTTP_HX_HISTORY_RESTORE_REQUEST="true")
            self.assertContains(response, "<html")
            self.assertIn("HX-Request", response["Vary"])
