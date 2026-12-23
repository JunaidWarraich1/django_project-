"""Read the code shown in the PDF guide from the real project files, so it cannot go out of date."""
import ast
import textwrap
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _read(path):
    return (BASE_DIR / path).read_text(encoding="utf-8")


def python_block(path, name):
    """Return the full source (with decorators) of a top-level function or class."""
    source = _read(path)
    for node in ast.parse(source).body:
        if getattr(node, "name", None) == name:
            first = min([node.lineno] + [d.lineno for d in node.decorator_list])
            return "\n".join(source.splitlines()[first - 1 : node.end_lineno])
    raise ValueError(f"{name} not found in {path}")


def text_block(path, start, end):
    """Return the lines from the first one containing `start` to the next one containing `end`."""
    lines = _read(path).splitlines()
    first = next((i for i, line in enumerate(lines) if start in line), None)
    if first is not None:
        for last in range(first, len(lines)):
            if end in lines[last]:
                return textwrap.dedent("\n".join(lines[first : last + 1]))
    raise ValueError(f"Block {start!r} ... {end!r} not found in {path}")


LIST = "templates/bookmarks/partials/bookmark_list.html"
CARD = "templates/bookmarks/partials/bookmark_card.html"

SNIPPETS = {
    "wants_partial": lambda: python_block("bookmarks/views.py", "wants_partial"),
    "search": lambda: text_block("templates/bookmarks/feed.html", '<input type="search"', 'transition-all">'),
    "toggle": lambda: text_block(CARD, "<button hx-post", "</button>"),
    "delete": lambda: text_block(CARD, "<button hx-delete", 'title="Delete Bookmark">'),
    "feed_view": lambda: python_block("bookmarks/views.py", "feed_view"),
    "domain": lambda: python_block("bookmarks/templatetags/bookmark_filters.py", "domain"),
    "highlight": lambda: python_block("bookmarks/templatetags/bookmark_filters.py", "highlight"),
    "profile": lambda: python_block("bookmarks/models.py", "UserProfile"),
    "importer": lambda: python_block("bookmarks/importer.py", "parse_and_import_bookmarks"),
    "folder": lambda: python_block("bookmarks/importer.py", "get_enclosing_folder"),
    "next_link": lambda: text_block(LIST, "{% if page_obj.has_next %}", "</a>"),
}
