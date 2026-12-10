"""Pure text rules for menu link titles.

No Django imports: the assistant domain layer reuses these rules (enforced by import-linter).
"""

import unicodedata


def normalize_link_title(value: str) -> str:
    """Trim surrounding whitespace; a title with no visible character becomes "".

    Whitespace (incl. NBSP) and invisible format characters (Unicode category Cf: zero-width
    space/joiner, BOM) render as nothing, so such a title is treated as missing.
    """
    value = value.strip()
    if all(ch.isspace() or unicodedata.category(ch) == "Cf" for ch in value):
        return ""
    return value
