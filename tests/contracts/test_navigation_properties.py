"""Property-based tests (Hypothesis) for navigation invariants (docs/specs/02-test-hardening.md).

Both properties go through the public seams only: `full_clean()` / `.title` on the model and
`get_menu_links()` on the service.
"""

import unicodedata

import pytest
from django.core.exceptions import ValidationError
from django.db import transaction
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from wagtail.models import Page

from navigation.models import Menu, MenuItem, SubMenuItem
from navigation.services import get_menu_links

pytestmark = pytest.mark.django_db

PBT_SETTINGS = settings(
    max_examples=200,
    deadline=None,  # DB round-trips make timing noisy
    suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
)

PAGE_SLUGS = ["home", "about", "services", "web-design", "consulting", "contact"]
EXTERNAL = "external"


def has_visible_char(text: str) -> bool:
    """Oracle: does `text` render as something a user can see and click?"""
    return any(not (ch.isspace() or unicodedata.category(ch) == "Cf") for ch in text)


# Titles mix letters and emoji with characters that render as nothing: spaces, NBSP,
# zero-width space / joiner, BOM, line breaks.
titles = st.text(
    alphabet=st.sampled_from(
        ["a", "Z", "\u00e9", "\U0001f468", " ", "\u00a0", "\u200b", "\u200d", "\ufeff", "\n"]
    ),
    max_size=8,
)
urls = st.sampled_from(["", "https://example.com", "https://wagtail.org/docs/?q=1"])


class TestLinkValidationProperty:
    @PBT_SETTINGS
    @given(has_page=st.booleans(), link_url=urls, link_title=titles)
    def test_valid_iff_one_target_and_visible_title(self, seeded, has_page, link_url, link_title):
        item = MenuItem(
            menu=Menu.objects.get(slug="main"),
            link_page=seeded["about"] if has_page else None,
            link_url=link_url,
            link_title=link_title,
        )
        one_target = has_page != bool(link_url)
        should_pass = one_target and (has_page or has_visible_char(link_title))

        try:
            item.full_clean()
        except ValidationError:
            assert not should_pass, f"valid link rejected: {item.__dict__}"
        else:
            assert should_pass, "invalid link accepted"
            # A link that passed validation must render a visible, clickable title.
            assert has_visible_char(item.title), f"blank title rendered: {item.title!r}"


# A menu spec is a list of (target, [sub-targets]); a target is a page slug or EXTERNAL.
targets = st.sampled_from([*PAGE_SLUGS, EXTERNAL])
menu_specs = st.lists(st.tuples(targets, st.lists(targets, max_size=3)), max_size=5)
page_flags = st.fixed_dictionaries(
    {slug: st.tuples(st.booleans(), st.booleans()) for slug in PAGE_SLUGS}
)  # slug -> (live, show_in_menus)


def link_kwargs(target, pages, n):
    if target == EXTERNAL:
        return {"link_url": f"https://example.com/{n}", "link_title": f"Ext {n}"}
    return {"link_page": pages[target]}


class TestVisibilityProperty:
    @PBT_SETTINGS
    @given(spec=menu_specs, flags=page_flags)
    def test_service_matches_reference_model(self, seeded, spec, flags):
        pages = {slug: seeded[slug] for slug in PAGE_SLUGS}

        def visible(target):
            return target == EXTERNAL or all(flags[target])

        def title(target, n):
            return f"Ext {n}" if target == EXTERNAL else pages[target].title

        # Each example runs in a savepoint that is rolled back, so examples are independent.
        with transaction.atomic():
            for slug, (live, show) in flags.items():
                Page.objects.filter(pk=pages[slug].pk).update(live=live, show_in_menus=show)
            menu = Menu.objects.create(title="PBT", slug="pbt")
            expected, n = [], 0
            for i, (target, subs) in enumerate(spec):
                n += 1
                parent_n = n
                parent = MenuItem(menu=menu, sort_order=i, **link_kwargs(target, pages, n))
                parent.save()
                expected_children = []
                for j, sub in enumerate(subs):
                    n += 1
                    SubMenuItem(parent=parent, sort_order=j, **link_kwargs(sub, pages, n)).save()
                    if visible(sub):
                        expected_children.append(title(sub, n))
                if visible(target):
                    expected.append((title(target, parent_n), expected_children))

            links = get_menu_links("pbt")
            actual = [(link.title, [c.title for c in link.children]) for link in links]

            assert actual == expected  # visibility, order, hidden parent hides its children
            assert all(c.children == [] for link in links for c in link.children)  # one level
            assert get_menu_links("pbt") == links  # deterministic
            transaction.set_rollback(True)
