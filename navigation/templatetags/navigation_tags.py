"""Menu rendering: a thin adapter over `navigation.services`.

{% menu "main" %}
{% menu "footer" template="navigation/footer_menu.html" %}
"""

from django import template
from django.template.loader import render_to_string
from wagtail.models import Page

from navigation.services import get_menu_links

register = template.Library()

DEFAULT_TEMPLATE = "navigation/menu.html"


@register.simple_tag(takes_context=True)
def menu(context, slug, template=DEFAULT_TEMPLATE):
    request = context.get("request")
    current_page = context.get("page")
    if not isinstance(current_page, Page):
        current_page = None
    links = get_menu_links(slug, current_page=current_page, request=request)
    return render_to_string(
        template,
        {"menu_slug": slug, "links": links, "request": request},
    )
