import csv
from functools import lru_cache
from pathlib import Path

from django import template
from django.conf import settings
from django.utils.html import escape
from django.utils.safestring import mark_safe

register = template.Library()

DEFAULT_ATTRS = (
    'fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round"'
)
ICONS_FILE = Path(settings.BASE_DIR) / "staticfiles" / "icons" / "icons.csv"


@lru_cache(maxsize=1)
def _load_icons():
    with ICONS_FILE.open(encoding="utf-8", newline="") as handle:
        return {row["name"]: row for row in csv.DictReader(handle)}


@register.simple_tag
def icon(name, css_class=""):
    """Render an inline SVG icon stored in staticfiles/icons/icons.csv."""
    row = _load_icons().get(name)
    if not row:
        return ""
    view_box = escape(row.get("viewBox") or "0 0 24 24")
    attrs = row.get("attrs") or DEFAULT_ATTRS
    classes = f' class="{escape(css_class)}"' if css_class else ""
    return mark_safe(
        f'<svg viewBox="{view_box}" {attrs}{classes} aria-hidden="true" '
        f'focusable="false">{row.get("body", "")}</svg>'
    )
