from django.test import SimpleTestCase

from guide_snippets import SNIPPETS


class GuideSnippetTests(SimpleTestCase):
    def test_every_snippet_is_found_in_the_real_files(self):
        for name, read in SNIPPETS.items():
            with self.subTest(name):
                self.assertTrue(read().strip())

    def test_highlight_snippet_is_the_escaping_version(self):
        self.assertIn("escape(text[last_end:match.start()])", SNIPPETS["highlight"]())
