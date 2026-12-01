"""Contract tests for the navigation service (docs/specs/01-core-module.md).

They pin the public behaviour of `navigation.services.get_menu_links` and `NavLink`,
independently of templates and HTML.
"""

import dataclasses

import pytest
from django.core.exceptions import ValidationError
from django.db import connection
from django.template import Context, Template
from django.template.loader import render_to_string
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext

from navigation.models import Menu, MenuItem, SubMenuItem
from navigation.services import NavLink, get_menu_links

pytestmark = pytest.mark.django_db


@pytest.fixture
def request_():
    return RequestFactory().get("/")


def titles(links):
    return [link.title for link in links]


class TestNavLinkDto:
    def test_fields(self):
        names = [f.name for f in dataclasses.fields(NavLink)]
        assert names == ["title", "url", "open_in_new_tab", "is_current", "is_ancestor", "children"]

    @pytest.mark.parametrize(
        ("is_current", "is_ancestor", "aria_current", "is_active"),
        [
            (True, False, "page", True),
            (False, True, "true", True),
            (True, True, "page", True),
            (False, False, None, False),
        ],
    )
    def test_active_properties(self, is_current, is_ancestor, aria_current, is_active):
        link = NavLink("T", "/t/", is_current=is_current, is_ancestor=is_ancestor)
        assert link.aria_current == aria_current
        assert link.is_active is is_active


class TestPositive:
    def test_main_menu_structure(self, seeded, request_):
        links = get_menu_links("main", request=request_)
        assert all(isinstance(link, NavLink) for link in links)
        assert titles(links) == ["Home", "About", "Services", "Contact"]
        assert [link.url for link in links] == ["/", "/about/", "/services/", "/contact/"]
        services = links[2]
        assert titles(services.children) == ["Web Design", "Consulting"]
        assert [c.url for c in services.children] == [
            "/services/web-design/",
            "/services/consulting/",
        ]

    def test_external_link(self, seeded, request_):
        external = get_menu_links("footer", request=request_)[-1]
        assert external == NavLink(
            title="Built with Wagtail", url="https://wagtail.org/", open_in_new_tab=True
        )

    def test_current_page(self, seeded, request_):
        links = get_menu_links("main", current_page=seeded["about"], request=request_)
        about = links[1]
        assert about.is_current and about.aria_current == "page"
        assert [link.is_active for link in links] == [False, True, False, False]

    def test_parent_of_current_page_is_ancestor(self, seeded, request_):
        links = get_menu_links("main", current_page=seeded["web-design"], request=request_)
        services = links[2]
        assert services.is_ancestor and services.aria_current == "true"
        assert services.children[0].is_current
        assert not services.children[1].is_active


class TestEdgeCases:
    @pytest.mark.parametrize("slug", ["nope", ""])
    def test_unknown_slug_returns_empty_list(self, seeded, slug):
        assert get_menu_links(slug) == []

    def test_empty_menu_returns_empty_list(self, db):
        Menu.objects.create(title="Empty", slug="empty")
        assert get_menu_links("empty") == []

    def test_no_current_page_means_nothing_active(self, seeded, request_):
        links = get_menu_links("main", request=request_)
        assert len(links) == 4
        assert not any(link.is_active for link in links)
        assert not any(child.is_active for link in links for child in link.children)

    def test_site_root_active_only_on_exact_match(self, seeded, request_):
        home_on_about = get_menu_links("main", current_page=seeded["about"], request=request_)[0]
        assert not home_on_about.is_active
        home_on_home = get_menu_links("main", current_page=seeded["home"], request=request_)[0]
        assert home_on_home.is_current

    def test_one_nesting_level(self, seeded, request_):
        links = get_menu_links("main", request=request_)
        assert any(link.children for link in links)  # guard: the dropdown is really there
        for link in links:
            assert all(child.children == [] for child in link.children)

    def test_page_not_in_menus_is_hidden(self, seeded, request_):
        about = seeded["about"]
        about.show_in_menus = False
        about.save()
        assert titles(get_menu_links("main", request=request_)) == ["Home", "Services", "Contact"]

    def test_unpublished_page_is_hidden(self, seeded, request_):
        seeded["contact"].unpublish()
        assert titles(get_menu_links("main", request=request_)) == ["Home", "About", "Services"]

    def test_hidden_parent_hides_its_children(self, seeded, request_):
        services = seeded["services"]
        services.show_in_menus = False
        services.save()
        links = get_menu_links("main", request=request_)
        assert titles(links) == ["Home", "About", "Contact"]
        assert all(link.children == [] for link in links)

    def test_hidden_child_is_dropped_parent_stays(self, seeded, request_):
        seeded["consulting"].unpublish()
        services = get_menu_links("main", request=request_)[2]
        assert titles(services.children) == ["Web Design"]


class TestInvalidInput:
    """Invalid links are rejected at the model layer before they can reach the service."""

    @pytest.mark.parametrize(
        ("fields", "error_keys"),
        [
            (
                {"link_url": "https://example.com", "link_title": "X", "page": True},
                {"link_page", "link_url"},
            ),
            ({"link_title": "Nowhere"}, {"link_page", "link_url"}),
            ({"link_url": "https://example.com"}, {"link_title"}),
        ],
        ids=["page-and-url", "no-target", "url-without-title"],
    )
    def test_link_validation(self, seeded, fields, error_keys):
        fields = dict(fields)
        if fields.pop("page", False):
            fields["link_page"] = seeded["about"]
        item = MenuItem(menu=Menu.objects.get(slug="main"), **fields)
        with pytest.raises(ValidationError) as exc:
            item.full_clean()
        assert set(exc.value.message_dict) >= error_keys


class TestPerformance:
    def test_query_count_does_not_grow_with_items(self, seeded, request_):
        def count_queries():
            with CaptureQueriesContext(connection) as ctx:
                links = get_menu_links("main", current_page=seeded["about"], request=request_)
            return len(ctx.captured_queries), len(links)

        get_menu_links("main", request=request_)  # warm Wagtail's site-root cache
        before, n_links = count_queries()
        assert before > 0 and n_links == 4  # guard: the menu is really read from the DB

        menu = Menu.objects.get(slug="main")
        extra = MenuItem(menu=menu, sort_order=10, link_page=seeded["about"])
        extra.save()
        for i, slug in enumerate(["web-design", "consulting", "contact"]):
            SubMenuItem(parent=extra, sort_order=i, link_page=seeded[slug]).save()

        after, n_links_after = count_queries()
        assert n_links_after == n_links + 1
        assert after == before


class TestTemplateAdapter:
    def test_tag_renders_service_output(self, seeded, request_):
        page = seeded["web-design"]
        rendered = Template('{% load navigation_tags %}{% menu "main" %}').render(
            Context({"request": request_, "page": page})
        )
        expected = render_to_string(
            "navigation/menu.html",
            {
                "menu_slug": "main",
                "links": get_menu_links("main", current_page=page, request=request_),
                "request": request_,
            },
        )
        assert rendered == expected
        assert 'href="/services/web-design/"' in rendered
        assert 'aria-current="page"' in rendered
