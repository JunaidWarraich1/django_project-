import re

from django.urls import reverse
from playwright.sync_api import expect

from bookmarks.models import Bookmark


def test_feed_page_opens_in_a_real_browser(logged_in_page, live_server):
    page = logged_in_page
    page.goto(live_server.url + reverse("feed"))
    assert page.locator("#new-bookmark-form").count() >= 1


def test_create_bookmark_without_page_reload(logged_in_page, live_server):
    page = logged_in_page
    page.goto(live_server.url + reverse("my_bookmarks"))

    # Put a marker in the page. A full reload would erase it.
    page.evaluate("window.__marker = 'still-here'")

    page.get_by_role("button", name="Add Bookmark").click()
    form = page.locator("#new-bookmark-form")
    form.locator("input[name=url]").fill("https://example.com/playwright-created")
    form.locator("input[name=title]").fill("Created by Playwright")
    form.get_by_role("button", name="Save Bookmark").click()

    # The new card appears in the list...
    card = page.locator("#bookmark-list article", has_text="Created by Playwright")
    expect(card).to_be_visible(timeout=10000)
    # ...the modal closes...
    expect(page.locator("#new-bookmark-modal")).to_be_hidden()
    # ...and the marker survived, so the page was NOT reloaded.
    assert page.evaluate("window.__marker") == "still-here"
    
    
def test_invalid_form_shows_error_and_keeps_modal_open(logged_in_page, live_server):
    page = logged_in_page
    page.goto(live_server.url + reverse("my_bookmarks"))
    page.evaluate("window.__marker = 'still-here'")

    page.get_by_role("button", name="Add Bookmark").click()
    form = page.locator("#new-bookmark-form")
    form.locator("input[name=url]").fill("https://example.com/too-long")
    form.locator("input[name=title]").fill("x" * 301)
    form.get_by_role("button", name="Save Bookmark").click()

    # The server's error message appears inside the modal...
    error = page.locator("#new-bookmark-modal .text-red-400").first
    expect(error).to_be_visible(timeout=10000)
    # ...the modal stays open...
    expect(page.locator("#new-bookmark-modal")).to_be_visible()
    # ...no bookmark was added...
    expect(page.locator("#bookmark-list article")).to_have_count(0)
    # ...and the page was not reloaded.
    assert page.evaluate("window.__marker") == "still-here"


def test_repeated_searches_update_list_and_url(logged_in_page, live_server, user):
    Bookmark.objects.create(
        user=user,
        url="https://example.com/django-htmx",
        title="Django HTMX Guide",
        is_private=False,
    )
    Bookmark.objects.create(
        user=user,
        url="https://example.com/django-testing",
        title="Django Testing Tips",
        is_private=True,
    )
    Bookmark.objects.create(
        user=user,
        url="https://example.com/python-packaging",
        title="Python Packaging Notes",
        is_private=False,
    )

    page = logged_in_page
    page.goto(live_server.url + reverse("my_bookmarks"))
    page.evaluate("window.__marker = 'still-here'")

    search = page.locator("#search-input")
    search.click()
    search.press_sequentially("Django")
    expect(page).to_have_url(re.compile(r"q=Django"), timeout=10000)
    expect(page.locator("#bookmark-list article")).to_have_count(2)

    search.fill("")
    search.press_sequentially("HTMX")
    expect(page).to_have_url(re.compile(r"q=HTMX"), timeout=10000)
    expect(page.locator("#bookmark-list article")).to_have_count(1)
    expect(page.locator("#bookmark-list article").first).to_contain_text("Django HTMX Guide")

    assert page.evaluate("window.__marker") == "still-here"


def test_search_escapes_malicious_title(logged_in_page, live_server, user):
    payload = '<img src=x onerror="window.__xss=true"> SafeSearch'
    Bookmark.objects.create(
        user=user,
        url="https://example.com/xss-check",
        title=payload,
        is_private=False,
    )

    page = logged_in_page
    page.goto(live_server.url + reverse("my_bookmarks"))

    search = page.locator("#search-input")
    search.click()
    search.press_sequentially("onerror")
    expect(page).to_have_url(re.compile(r"q=onerror"), timeout=10000)

    cards = page.locator("#bookmark-list article")
    expect(cards).to_have_count(1)
    expect(cards.first).to_contain_text(payload)
    assert page.locator("#bookmark-list img").count() == 0
    assert page.evaluate("window.__xss || false") is False


def test_pagination_keeps_search_term(logged_in_page, live_server, user):
    for i in range(12):
        Bookmark.objects.create(
            user=user,
            url=f"https://example.com/alpha-{i}",
            title=f"Alpha Reference {i:02d}",
            is_private=False,
        )
    for i in range(2):
        Bookmark.objects.create(
            user=user,
            url=f"https://example.com/beta-{i}",
            title=f"Beta Reference {i:02d}",
            is_private=False,
        )

    page = logged_in_page
    page.goto(live_server.url + reverse("my_bookmarks"))
    page.evaluate("window.__marker = 'still-here'")

    search = page.locator("#search-input")
    search.click()
    search.press_sequentially("Alpha")
    expect(page).to_have_url(re.compile(r"q=Alpha"), timeout=10000)
    expect(page.locator("#bookmark-list article")).to_have_count(10)
    expect(page.locator("#bookmark-list nav")).to_contain_text("Page 1 of 2")

    page.locator("#bookmark-list nav").get_by_role("link", name=re.compile(r"Next")).click()
    expect(page).to_have_url(re.compile(r"page=2"), timeout=10000)
    expect(page).to_have_url(re.compile(r"q=Alpha"))
    expect(page.locator("#bookmark-list nav")).to_contain_text("Page 2 of 2")
    expect(page.locator("#bookmark-list article")).to_have_count(2)
    expect(page.locator("#bookmark-list").first).not_to_contain_text("Beta Reference")

    assert page.evaluate("window.__marker") == "still-here"


def test_toggle_privacy_without_page_reload(logged_in_page, live_server, user):
    bookmark = Bookmark.objects.create(
        user=user,
        url="https://example.com/toggle-privacy",
        title="Privacy Toggle Item",
        is_private=False,
    )

    page = logged_in_page
    page.goto(live_server.url + reverse("my_bookmarks"))
    page.evaluate("window.__marker = 'still-here'")

    card = page.locator(f"#bookmark-{bookmark.id}")
    toggle_btn = card.get_by_title("Click to toggle privacy")
    expect(toggle_btn).to_contain_text("Public")

    toggle_btn.click()
    expect(card.get_by_title("Click to toggle privacy")).to_contain_text("Private", timeout=10000)
    bookmark.refresh_from_db()
    assert bookmark.is_private is True

    card.get_by_title("Click to toggle privacy").click()
    expect(card.get_by_title("Click to toggle privacy")).to_contain_text("Public", timeout=10000)
    bookmark.refresh_from_db()
    assert bookmark.is_private is False

    assert page.evaluate("window.__marker") == "still-here"


def test_delete_bookmark_without_page_reload(logged_in_page, live_server, user):
    bookmark = Bookmark.objects.create(
        user=user,
        url="https://example.com/delete-me",
        title="Bookmark To Delete",
        is_private=False,
    )

    page = logged_in_page
    page.goto(live_server.url + reverse("my_bookmarks"))
    page.evaluate("window.__marker = 'still-here'")

    card = page.locator(f"#bookmark-{bookmark.id}")
    expect(card).to_be_visible()

    page.on("dialog", lambda d: d.accept())
    card.get_by_title("Delete Bookmark").click()

    expect(card).to_have_count(0, timeout=10000)
    assert not Bookmark.objects.filter(pk=bookmark.id).exists()
    assert page.evaluate("window.__marker") == "still-here"


def test_first_bookmark_hides_the_empty_message(logged_in_page, live_server):
    page = logged_in_page
    page.goto(live_server.url + reverse("my_bookmarks"))

    page.get_by_role("button", name="Add Bookmark").click()
    form = page.locator("#new-bookmark-form")
    form.locator("input[name=url]").fill("https://example.com/first")
    form.locator("input[name=title]").fill("My first link")
    form.get_by_role("button", name="Save Bookmark").click()

    expect(page.locator("#bookmark-list article")).to_have_count(1, timeout=10000)
    expect(page.locator("#bookmark-list .empty-state")).to_be_hidden()
