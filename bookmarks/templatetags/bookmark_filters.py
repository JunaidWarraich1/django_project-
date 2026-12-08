import re
from urllib.parse import urlparse

from django import template
from django.utils.html import escape, format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter(name="domain")
def domain(value):
    if not value:
        return ""
    try:
        parsed = urlparse(value)
        netloc = parsed.netloc or parsed.path
        if netloc.startswith("www."):
            netloc = netloc[4:]
        return netloc
    except Exception:
        return value


@register.filter(name="highlight")
def highlight(text, query):
    if not text:
        return ""
    text = str(text)
    if not query:
        return text  # Django escapes plain text automatically

    pattern = re.compile(re.escape(query), re.IGNORECASE)
    parts = []
    last_end = 0

    for match in pattern.finditer(text):
        # text before the match: escape it
        parts.append(escape(text[last_end:match.start()]))
        # the matched word: escaped automatically by format_html
        parts.append(
            format_html(
                '<mark class="bg-amber-400/20 text-amber-300 px-0.5 rounded font-medium">{}</mark>',
                match.group(0),
            )
        )
        last_end = match.end()

    # text after the last match: escape it
    parts.append(escape(text[last_end:]))
    return mark_safe("".join(parts))
