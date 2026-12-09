"""The Wagtail adapter maps the real page tree to domain `PageNode`s."""

import pytest

from assistant.application.suggest_menu import suggest_menu
from assistant.domain.errors import SuggestionRejected
from assistant.domain.models import MenuSuggestion, SuggestedItem
from assistant.infrastructure.fake import FakeMenuSuggester
from assistant.infrastructure.pages import load_page_nodes

pytestmark = pytest.mark.django_db


def test_nodes_mirror_the_seeded_tree(seeded):
    nodes = {node.page_id: node for node in load_page_nodes()}
    home, about = seeded["home"], seeded["about"]

    assert nodes[about.pk].title == about.title
    assert nodes[about.pk].parent_id == home.pk
    assert nodes[home.pk].live and nodes[home.pk].show_in_menus


def test_unpublished_page_from_the_db_is_rejected(seeded):
    about = seeded["about"]
    about.unpublish()
    fake = FakeMenuSuggester(MenuSuggestion(items=(SuggestedItem("About", about.pk),)))

    with pytest.raises(SuggestionRejected) as exc:
        suggest_menu("main", load_page_nodes(), fake)
    assert exc.value.code == "hidden_page"
