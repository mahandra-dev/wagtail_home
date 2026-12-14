"""The real read-only tools against the seeded site, through the allowlisted registry."""

import json

import pytest

from assistant.infrastructure.llm.tools import default_registry
from assistant.infrastructure.menus import current_menu_page_ids

pytestmark = pytest.mark.django_db


@pytest.fixture
def registry():
    return default_registry()


def call(registry, name, arguments):
    outcome = registry.execute(name, json.dumps(arguments))
    return outcome.ok, json.loads(outcome.content)


def test_only_allowlisted_tools_are_offered(registry):
    names = [spec["function"]["name"] for spec in registry.specs()]
    assert names == ["get_menu", "list_pages"]
    params = registry.specs()[0]["function"]["parameters"]
    assert params["additionalProperties"] is False


def test_list_pages_root_and_children(registry, seeded):
    ok, root = call(registry, "list_pages", {})
    assert ok
    assert [p["title"] for p in root["pages"]] == ["Home"]

    ok, children = call(registry, "list_pages", {"parent_id": seeded["home"].pk})
    assert ok
    by_title = {p["title"]: p for p in children["pages"]}
    assert set(by_title) == {"About", "Services", "Contact"}
    assert by_title["Services"]["has_children"] is True
    assert by_title["About"]["has_children"] is False


def test_draft_and_hidden_pages_never_reach_the_model(registry, seeded):
    seeded["about"].unpublish()
    seeded["contact"].show_in_menus = False
    seeded["contact"].save()

    _, children = call(registry, "list_pages", {"parent_id": seeded["home"].pk})
    assert [p["title"] for p in children["pages"]] == ["Services"]

    ok, result = call(registry, "list_pages", {"parent_id": seeded["about"].pk})
    assert not ok
    assert result["error"] == "tool_error"


def test_get_menu_returns_current_items(registry, seeded):
    ok, menu = call(registry, "get_menu", {"slug": "main"})
    assert ok
    assert [i["title"] for i in menu["items"]] == ["Home", "About", "Services", "Contact"]
    services = menu["items"][2]
    assert [c["title"] for c in services["children"]] == ["Web Design", "Consulting"]

    _, footer = call(registry, "get_menu", {"slug": "footer"})
    external = footer["items"][2]
    assert external == {"page_id": None, "title": "Built with Wagtail", "children": []}
    assert "wagtail.org" not in json.dumps(footer)  # URLs are not exposed to the model


def test_unknown_menu_is_a_tool_error(registry, seeded):
    ok, result = call(registry, "get_menu", {"slug": "nope"})
    assert (ok, result["error"]) == (False, "tool_error")


@pytest.mark.parametrize(
    "slug", ["../../.env", "main; DROP TABLE navigation_menu", "MAIN", "", "a" * 51, "main\n"]
)
def test_injection_in_menu_slug_is_rejected_before_execution(registry, seeded, slug):
    ok, result = call(registry, "get_menu", {"slug": slug})
    assert (ok, result["error"]) == (False, "invalid_arguments")


@pytest.mark.parametrize("parent_id", [0, -1, 2**31, "1 OR 1=1"])
def test_bad_parent_id_is_rejected_before_execution(registry, seeded, parent_id):
    ok, result = call(registry, "list_pages", {"parent_id": parent_id})
    assert (ok, result["error"]) == (False, "invalid_arguments")


def test_current_menu_page_ids_cover_both_levels(seeded):
    ids = current_menu_page_ids("main")
    expected = {"home", "about", "services", "web-design", "consulting", "contact"}
    assert ids == {seeded[slug].pk for slug in expected}
    assert current_menu_page_ids("nope") == frozenset()
