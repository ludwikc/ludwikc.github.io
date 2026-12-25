"""Compile the selected document graph once, before a renderer can see it."""

import html
import posixpath
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from hashlib import md5
from pathlib import PurePosixPath
from unicodedata import normalize
from urllib.parse import quote, unquote

import yaml
from markdown.extensions.toc import slugify

from .document import PublicDocument
from .routes import Route, plan_routes


class ContentError(ValueError):
    """Report a code only, even when the unresolved target is private."""


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    anchor: str
    fragment: str
    context: str


@dataclass(frozen=True)
class Plan:
    pages: dict[str, str]
    routes: tuple[Route, ...]
    edges: tuple[Edge, ...]
    assets: tuple[str, ...]
    last_modified: dict[str, str]


def markdown_path(url: str) -> str:
    path = unquote(url.lstrip("/"))
    return path + "index.md" if url.endswith("/") else path.removesuffix(".html") + ".md"


def _key(text: str) -> str:
    return normalize("NFC", text).casefold()


def _relative(source: str, target: str) -> str:
    return quote(posixpath.relpath(target, posixpath.dirname(source) or "."))


def _label(text: str) -> str:
    return re.sub(r"([\\\[\]`*_])", r"\\\1", html.escape(" ".join(text.split())))


# Mask fenced and inline code before inspecting headings or references. A comment
# consumes its entire range, including apparent code delimiters inside the comment.
_SPECIAL = re.compile(r"(?m)^ {0,3}(?P<fence>`{3,}|~{3,})[^\n]*|(?P<inline>`+)|%%")
_HEADING = re.compile(r"(?m)^(#{1,6})[ \t]+(.+?)[ \t]*$")
_LINK = re.compile(
    r"(?P<embed>!)?(?:\[\[(?P<wiki>[^\[\]\n]+)\]\]|\[(?P<label>[^\]\n]*)\]\((?P<url>[^)\n]+)\))"
)
_UNSAFE = re.compile(
    r"(?im)<(?:/?[a-z!]|[?])|\{[^}\n]*(?:\bon\w+\s*=|\bstyle\s*=)|^\s*(?:--8<--|\[[^\]]+\]:)|!\[[^\]]*\]\["
)


def _tokenize(text: str) -> tuple[str, list[str]]:
    if "\x00" in text:
        raise ContentError("invalid_character")
    out, code = [], []
    cursor = 0
    while match := _SPECIAL.search(text, cursor):
        out.append(text[cursor : match.start()])
        cursor = match.end()
        if match[0] == "%%":
            end = text.find("%%", cursor)
            if end < 0:
                raise ContentError("unclosed_comment")
            cursor = end + 2
            continue
        if fence := match["fence"]:
            closing = re.compile(r"(?m)^ {0,3}" + fence[0] + "{" + str(len(fence)) + r",}[ \t]*$")
        else:
            closing = re.compile(r"(?<!`)" + match[0] + r"(?!`)")
        stop = closing.search(text, cursor)
        if not stop:
            raise ContentError("unclosed_code")
        cursor = stop.end()
        out.append(f"\x00{len(code)}\x00")
        code.append(text[match.start() : cursor])
    out.append(text[cursor:])
    clean = "".join(out)
    if _UNSAFE.search(clean):
        raise ContentError("unsupported_markup")
    return clean, code


def _headings(text: str) -> tuple[str, dict[str, str]]:
    headings: dict[str, str] = {}

    def add(match: re.Match[str]) -> str:
        value = match[2].strip()
        custom = re.search(r"\s+\{#([\w.-]+)\}$", value)
        if custom:
            value = value[: custom.start()]
        anchor = custom[1] if custom else slugify(value, "-")
        if not anchor or anchor in headings.values():
            raise ContentError("ambiguous_heading")
        headings[_key(value)] = anchor
        headings[_key(anchor)] = anchor
        return f"{match[1]} {value} {{#{anchor}}}"

    return _HEADING.sub(add, text), headings


def _asset(raw: str) -> str:
    if PurePosixPath(raw).suffix.lower() not in {
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".svg",
        ".txt",
        ".csv",
    }:
        raise ContentError("unsupported_embed")
    parts = raw.split("/")
    if len(parts) == 1:
        parts.insert(0, "_attachments")
    if parts[0] != "_attachments" or any(
        not re.fullmatch(r"[\w-][\w .-]*", p) or p.endswith((".", " ")) for p in parts
    ):
        raise ContentError("invalid_asset")
    return "/".join(parts)


class _Index:
    def __init__(self, docs: dict[str, PublicDocument], routes: tuple[Route, ...]):
        self.routes = {r.source_id: r for r in routes}
        self.names: dict[str, set[str]] = defaultdict(set)
        self.paths: dict[str, set[str]] = defaultdict(set)
        self.headings: dict[str, dict[str, str]] = {}
        self.text: dict[str, tuple[str, list[str]]] = {}
        for source, route in self.routes.items():
            note = docs[source].note
            self.paths[_key(source)].add(source)
            if route.redirect:
                continue
            aliases = note.metadata.get("aliases", [])
            if isinstance(aliases, str):
                aliases = [aliases]
            if not isinstance(aliases, list) or not all(isinstance(a, str) for a in aliases):
                raise ContentError("invalid_alias")
            for name in [*aliases, PurePosixPath(source).stem, route.title]:
                self.names[_key(name)].add(source)
            clean, code = _tokenize(note.body.replace("\r\n", "\n"))
            clean, self.headings[source] = _headings(clean)
            self.text[source] = (clean, code)

    def resolve(self, source: str, target: str, wiki: bool) -> str:
        if not target:
            return source
        file = target if target.lower().endswith(".md") else target + ".md"
        relative = posixpath.normpath(posixpath.join(posixpath.dirname(source), file))
        choices = self.paths.get(_key(relative))
        if not choices and wiki:
            choices = self.paths.get(_key(file)) or self.names.get(_key(target))
        if not choices:
            raise ContentError("unresolved_link")
        if len(choices) > 1:
            raise ContentError("ambiguous_link")
        dest = next(iter(choices))
        if self.routes[dest].redirect:
            raise ContentError("redirect_link")
        return dest


def _context(text: str, link: re.Match[str], label: str) -> str:
    """Quote only short, plain prose. Never paste other Markdown or literal spans."""
    left = text[max(0, link.start() - 150) : link.start()].split("\n")[-1]
    right = text[link.end() : link.end() + 150].split("\n")[0]
    if not (left.strip() or right.strip()):
        return ""
    sentence = " ".join((left + label + right).split())
    if not re.fullmatch(r"""[\w .,;?!'’"“”()—–-]{1,150}""", sentence):
        return ""
    return _label(sentence)


def _last_modified(metadata: dict[str, object]) -> str | None:
    value = metadata.get("update", metadata.get("date"))
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            pass
    raise ContentError("invalid_date")


def compile_notes(
    documents: tuple[PublicDocument, ...],
    *,
    directory_urls: bool = True,
    backlinks: bool = True,
    backlink_title: str = "Referenced by",
) -> Plan:
    routes = plan_routes(documents, directory_urls=directory_urls)
    if not routes:
        raise ContentError("empty_selection")
    docs = {d.source_id: d for d in documents}
    index = _Index(docs, routes)
    assets: set[str] = set()
    incoming: dict[str, list[Edge]] = defaultdict(list)
    edges: list[Edge] = []
    pages: dict[str, str] = {}
    dates: dict[str, str] = {}

    def render(source: str) -> str:
        current = markdown_path(index.routes[source].url)
        clean, code = index.text[source]
        occurrences: dict[str, int] = defaultdict(int)

        def link(match: re.Match[str]) -> str:
            wiki = match["wiki"] is not None
            if wiki:
                raw, _, label = match["wiki"].partition("|")
            else:
                raw, label = match["url"], match["label"]
                if re.match(r"^(?:https?://|mailto:)", raw, re.I) and not match["embed"]:
                    return match[0]
            target, _, fragment = unquote(raw.strip()).partition("#")
            if "\\" in target or target.startswith("/") or "\x00" in target:
                raise ContentError("invalid_target")
            if match["embed"] or target.startswith("_attachments/"):
                asset = _asset(target)
                assets.add(asset)
                url = _relative(current, "media/" + asset.split("/", 1)[1])
                display = _label(PurePosixPath(asset).name if wiki else label)
                if not match["embed"] or asset.lower().endswith((".txt", ".csv")):
                    return f"[{display}]({url})"
                attrs = "loading=lazy"
                if wiki and label:
                    size = re.fullmatch(r"([1-9]\d{0,3})(?:x([1-9]\d{0,3}))?", label)
                    if not size:
                        raise ContentError("invalid_dimensions")
                    attrs += f" width={size[1]}"
                    if size[2]:
                        attrs += f" height={size[2]}"
                return f"![{display}]({url}){{{attrs}}}"
            dest = index.resolve(source, target, wiki)
            heading = index.headings[dest].get(_key(fragment), "")
            if fragment and not heading:
                raise ContentError("unresolved_heading")
            url = _relative(current, markdown_path(index.routes[dest].url))
            if heading:
                url += "#" + heading
            # Keep Publisher's first jump ID, disambiguate later occurrences.
            base = md5(
                (target if target.endswith(".md") else target + ".md").encode(),
                usedforsecurity=False,
            ).hexdigest()
            occurrences[base] += 1
            anchor = base if occurrences[base] == 1 else f"{base}-{occurrences[base]}"
            context = _context(clean, match, label or index.routes[dest].title)
            edge = Edge(source, dest, anchor, heading, context)
            edges.append(edge)
            if source != dest:
                incoming[dest].append(edge)
            display = _label(label or target or fragment)
            return f"[{display}]({url}){{#{anchor}}}"

        transformed = _LINK.sub(link, clean)
        if "[[" in transformed or "![[" in transformed:
            raise ContentError("malformed_link")
        return re.sub(r"\x00(\d+)\x00", lambda m: code[int(m[1])], transformed)

    for r in routes:
        if not r.redirect:
            pages[markdown_path(r.url)] = render(r.source_id)
    for r in routes:
        if r.redirect:
            continue
        p = markdown_path(r.url)
        meta = docs[r.source_id].note.metadata
        if updated := _last_modified(meta):
            dates[r.url] = updated
        header = {"title": r.title}
        for k in ("description", "author"):
            if isinstance(meta.get(k), str):
                header[k] = str(meta[k])
        if any(
            "%%" in value or "<" in value or "[[" in value or "\n" in value
            for value in header.values()
        ):
            raise ContentError("unsafe_display_metadata")
        text = pages[p]
        if backlinks and incoming[r.source_id]:
            text += f"\n\n## {_label(backlink_title)}\n\n"
            for edge in incoming[r.source_id]:
                original = index.routes[edge.source]
                url = _relative(p, markdown_path(original.url))
                suffix = f" — {edge.context}" if edge.context else ""
                text += f"- [{_label(original.title)}]({url}#{edge.anchor}){suffix}\n"
        pages[p] = (
            "---\n" + yaml.safe_dump(header, allow_unicode=True) + "---\n\n" + text.rstrip() + "\n"
        )
    return Plan(pages, routes, tuple(edges), tuple(sorted(assets)), dates)
