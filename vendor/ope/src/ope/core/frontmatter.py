"""Read one delimited YAML header without rewriting the Markdown body."""

import re
from collections.abc import Hashable
from dataclasses import dataclass

import yaml
from yaml.nodes import MappingNode

from .publication import MISSING, Decision, decide_publication

_OPEN = re.compile(r"---[ \t]*(?:\r?\n|\Z)")
_CLOSE = re.compile(r"^(?:---|\.\.\.)[ \t]*(?:\r?\n|\Z)", re.MULTILINE)


class _Loader(yaml.SafeLoader):
    def construct_mapping(self, node: MappingNode, deep: bool = False) -> dict[Hashable, object]:
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=True)
            if not isinstance(key, str) or key in result or key == "<<":
                raise ValueError
            if key.strip().casefold() == "publish" and key != "publish":
                raise ValueError
            result[key] = self.construct_object(value_node, deep=deep)
        return result


# Narrow boolean recognition locally, without changing the global PyYAML loader.
_BOOL = "tag:yaml.org,2002:bool"
_Loader.yaml_implicit_resolvers = {
    key: [rule for rule in rules if rule[0] != _BOOL]
    for key, rules in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
_Loader.add_implicit_resolver(_BOOL, re.compile(r"^(?:true|false)$"), ["t", "f"])


@dataclass(frozen=True, slots=True, repr=False)
class Note:
    metadata: dict[str, object]
    body: str
    valid: bool = True

    def decision(self, *, ancestor_denied: bool) -> Decision:
        return decide_publication(
            self.metadata.get("publish", MISSING),
            metadata_valid=self.valid,
            ancestor_denied=ancestor_denied,
        )


def _read_header(header: str) -> dict[str, object]:
    # Refuse tags, aliases and anchors before constructing any objects.
    for event in yaml.parse(header, Loader=_Loader):
        if getattr(event, "tag", None) is not None or getattr(event, "anchor", None) is not None:
            raise ValueError
    metadata = yaml.load(header, Loader=_Loader)
    if metadata is None and not header.strip():
        return {}
    if not isinstance(metadata, dict):
        raise ValueError
    return metadata


def parse_note(text: str) -> Note:
    """Discard invalid input instead of exposing parser errors or partially parsed fields."""
    text = text.removeprefix("\ufeff")
    opening = _OPEN.match(text)
    if not opening:
        return Note({}, text)
    closing = _CLOSE.search(text, opening.end())
    if not closing:
        return Note({}, "", valid=False)
    try:
        metadata = _read_header(text[opening.end() : closing.start()])
    except (yaml.YAMLError, ValueError, OverflowError, RecursionError):
        return Note({}, "", valid=False)
    return Note(metadata, text[closing.end() :])
