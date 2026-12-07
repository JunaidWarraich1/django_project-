import os

import pytest
from django.contrib.auth import get_user_model

# Playwright's sync API runs an event loop, and Django refuses database
# calls inside one unless we say it is OK for these tests.
os.environ.setdefault("DJANGO_ALLOW_ASYNC_UNSAFE", "true")


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        chromium = p.chromium.launch()
        yield chromium
        chromium.close()


@pytest.fixture
def page(browser):
    context = browser.new_context()
    page = context.new_page()
    yield page
    context.close()


@pytest.fixture
def user(transactional_db):
    return get_user_model().objects.create_user("e2e_user", password="T7#vq9!Lm2xR")


@pytest.fixture
def logged_in_page(page, live_server, user):
    from django.test import Client

    client = Client()
    client.force_login(user)
    session_cookie = client.cookies["sessionid"].value
    page.context.add_cookies(
        [{"name": "sessionid", "value": session_cookie, "url": live_server.url}]
    )
    return page