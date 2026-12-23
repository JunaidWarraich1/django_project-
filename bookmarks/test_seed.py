from django.contrib.auth.models import User
from django.test import TestCase, override_settings

import seed_demo

from .models import Tag


class SeedDemoTests(TestCase):
    @override_settings(DEBUG=False)
    def test_refuses_to_create_demo_accounts_in_production(self):
        with self.assertRaises(SystemExit):
            seed_demo.seed()
        self.assertFalse(User.objects.exists())

    @override_settings(DEBUG=True)
    def test_works_in_development_when_a_tag_already_exists(self):
        Tag.objects.create(name="Python", slug="python")
        seed_demo.seed()
        self.assertTrue(User.objects.filter(username="alex").exists())
