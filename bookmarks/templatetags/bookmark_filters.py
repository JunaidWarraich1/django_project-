import re
from urllib.parse import urlparse
from django import template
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
    if not text or not query:
        return text
    pattern = re.compile(re.escape(query), re.IGNORECASE)
    highlighted = pattern.sub(
        lambda m: f'<mark class="bg-amber-400/20 text-amber-300 px-0.5 rounded font-medium">{m.group(0)}</mark>',
        str(text),
    )
    return mark_safe(highlighted)
