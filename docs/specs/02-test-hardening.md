# Spec 02 — Test hardening: seams, property-based tests, mutation gate

Hardens the test suite of the navigation module ([spec 01](01-core-module.md)): every test must
go through a public seam, fail on a stubbed implementation, and kill hand-made mutants. Core
invariants are checked by Hypothesis on generated input instead of a few hand-picked examples.

## 1. Seams audit

The module has three public seams; tests use only these, with no mocks and no private helpers
(`_build_link` is never imported):

| Seam | Used by |
| :--- | :--- |
| `navigation.services.get_menu_links()` / `NavLink` | contract, property tests |
| `LinkFields.full_clean()` / `.title` (model validation) | invalid-input, property, regression tests |
| `{% menu %}` template tag | adapter test |

### "Returned nothing" litmus test

The body of `get_menu_links` was replaced with `return None` and then with `return []`:

| Stub | Before | After |
| :--- | :--- | :--- |
| `return None` | 2 service-calling tests green (query count, adapter) | all service-calling tests red |
| `return []` | 6 more green (+ nesting level, nothing active, 2 hidden-page tests) | only the 3 tests whose contract *is* `[]` stay green (unknown slug ×2, empty menu) |

Weak tests found and fixed:

- `TestPerformance` compared `0 == 0` queries on a stub → now asserts the menu is really read
  (`before > 0`, 4 links, one more link after adding an item).
- `TestTemplateAdapter` compared two empty renders → now also asserts real `href` and
  `aria-current` in the HTML.
- `test_one_nesting_level` looped over a possibly empty list → guard that a dropdown exists.
- `test_no_current_page_*`, `test_page_not_in_menus_is_hidden`, `test_unpublished_page_is_hidden`
  only checked absence → now assert the exact remaining titles.

## 2. Property-based tests (`tests/contracts/test_navigation_properties.py`)

Hypothesis, `max_examples=200`, run by `make test` / `make ci`.

**P1 — link validation is an iff.** For any `has_page × link_url × link_title`, where titles are
drawn from letters, emoji, spaces, NBSP, zero-width space/joiner, BOM and newlines:

```
full_clean() passes  ⇔  exactly one target  ∧  (page link  ∨  title has a visible character)
full_clean() passes  ⇒  item.title has a visible character
```

**P2 — service equals a reference model.** For any menu (0–5 items, 0–3 sub-items each, page or
external targets) and any `live` / `show_in_menus` flags of the six demo pages,
`get_menu_links()` returns exactly what a 6-line reference implementation predicts: the same
visible titles in `sort_order`, children only under visible parents, one nesting level, and an
identical result on a second call (determinism). Each example runs in a rolled-back savepoint.

## 3. Counterexample and root-cause fix

P1 failed immediately; the shrunk counterexample:

```
has_page=False, link_url="https://example.com", link_title=" "
```

An external link titled with whitespace passed validation and rendered as an empty, unclickable
menu entry. The same class: NBSP, and zero-width characters (U+200B, U+200D, U+FEFF), which
Django's form-level `strip()` does not remove — so U+200B is reproducible through the admin.
A page link with such a title showed a blank entry instead of falling back to the page title.

**Root cause:** `LinkFields.clean()` tested `not self.link_title` (empty string), not "has no
visible character".

**Fix:** `navigation.models.normalize_link_title()` trims surrounding whitespace and turns a title
with no visible character (only whitespace / Unicode category `Cf`) into `""`; `clean()` applies
it before the existing rules. The existing rules then do the right thing: external links require
a title, page links fall back to the page title. No `try/except`, no early returns in the service.

**Pinned:** `tests/contracts/test_navigation_regressions.py` — the shrunk example plus NBSP,
zero-width space, BOM+newline and ZWJ variants, for both external and page links (11 tests, all
red before the fix).

## 4. Mutation gate

Manual mutants, full suite via `make test`:

| # | Mutation | Killed by |
| :--- | :--- | :--- |
| M1 | `services.py`: `target.depth > 2` → `>= 2` | 3 tests (site root active only on exact match) |
| M2 | `services.py`: drop top-level `is_visible()` filter | P2 + 4 visibility tests |
| M3 | `services.py`: drop `prefetch_related` | query-count test |
| M4 | `models.py`: `is_visible` `and` → `or` | P2 + 4 visibility tests |
| M5 | `models.py`: ignore `Cf` chars in `normalize_link_title` | P1 + 6 regression tests |

5 / 5 mutants killed.

## Constraints

- PBT dependency is dev-only (`uv add --dev hypothesis`); no runtime dependencies added.
- No changes to the service contract (spec 01); the fix lives in model validation, where the
  "exactly one target" rule already lives.
- `make ci` must pass.
