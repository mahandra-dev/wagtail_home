"""Regression tests pinned from Hypothesis counterexamples (docs/specs/02-test-hardening.md).

Counterexample found by `test_valid_iff_one_target_and_visible_title` after shrinking:
    has_page=False, link_url="https://example.com", link_title=" "
An external link whose title has no visible character passed validation and rendered as an
empty, unclickable menu entry. The same class covers NBSP and zero-width characters, which
Django's form-level `strip()` does not remove (U+200B survives the admin form).
"""

import pytest
from django.core.exceptions import ValidationError

from navigation.models import Menu, MenuItem

pytestmark = pytest.mark.django_db

INVISIBLE_TITLES = [" ", "\u00a0", "\u200b", "\ufeff\n", " \u200d "]
INVISIBLE_IDS = ["space", "nbsp", "zero-width-space", "bom-newline", "zwj"]


@pytest.fixture
def menu(seeded):
    return Menu.objects.get(slug="main")


@pytest.mark.parametrize("link_title", INVISIBLE_TITLES, ids=INVISIBLE_IDS)
def test_external_link_with_invisible_title_is_rejected(menu, link_title):
    item = MenuItem(menu=menu, link_url="https://example.com", link_title=link_title)
    with pytest.raises(ValidationError) as exc:
        item.full_clean()
    assert set(exc.value.message_dict) == {"link_title"}


@pytest.mark.parametrize("link_title", INVISIBLE_TITLES, ids=INVISIBLE_IDS)
def test_page_link_with_invisible_title_falls_back_to_page_title(menu, seeded, link_title):
    item = MenuItem(menu=menu, link_page=seeded["about"], link_title=link_title)
    item.full_clean()
    assert item.link_title == ""
    assert item.title == "About"


def test_visible_title_is_kept_but_trimmed(menu):
    item = MenuItem(menu=menu, link_url="https://example.com", link_title="  Docs\u00a0")
    item.full_clean()
    assert item.title == "Docs"
