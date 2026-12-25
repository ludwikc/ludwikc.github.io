"""In-memory publication preflight for an agent host. No writes or network calls."""

import yaml

from .core.frontmatter import parse_note
from .core.publication import Decision


def check_draft(
    markdown: str, *, ancestor_denied: bool, publication_authorized: bool = False
) -> Decision:
    """The host supplies folder policy and authorization outside model-controlled data."""
    result = parse_note(markdown).decision(ancestor_denied=ancestor_denied)
    return result.with_authorization(publication_authorized)


def compose_draft(*, title: str, body: str) -> str:
    """Return Markdown, keeping all model-supplied text outside publication controls."""
    header = yaml.safe_dump({"title": title, "publish": False}, allow_unicode=True, sort_keys=False)
    return f"---\n{header}---\n{body}"
