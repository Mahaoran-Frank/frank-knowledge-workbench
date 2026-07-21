from __future__ import annotations

import re
from pathlib import Path


WIKI_LINK_PATTERN = re.compile(
    r"\[\[([^\[\]|#]+)(?:#[^\[\]|]+)?(?:\|[^\[\]]+)?\]\]"
)


def extract_wiki_link_targets(markdown: str) -> list[str]:
    """Return the target note names from Obsidian-style wiki links."""
    return [match.group(1).strip() for match in WIKI_LINK_PATTERN.finditer(markdown)]


def wiki_link_key(value: str) -> str:
    """Normalize a wiki-link target or Markdown filename for comparison."""
    filename = Path(value.strip()).name
    if filename.casefold().endswith(".md"):
        filename = filename[:-3]
    return filename.casefold()
