"""Plan public URLs without importing a site generator or reading the vault."""

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from unicodedata import normalize
from urllib.parse import quote, unquote, urlsplit

from pymdownx.slugs import slugify

from .document import PublicDocument

_slugify = slugify(case="lower", normalize="NFD")


class RouteError(ValueError):
    """Validation failure with no source or target in the message."""


@dataclass(frozen=True, slots=True)
class Route:
    source_id: str
    title: str
    url: str
    redirect: str | None = None


def _segment(value: object) -> str:
    if not isinstance(value, str):
        raise RouteError("invalid_slug")
    value = normalize("NFC", value)
    if not re.fullmatch(r"[\w-][\w .-]*", value) or value.endswith((".", " ")):
        raise RouteError("invalid_slug")
    return value


def _generated_slug(text: str) -> str:
    # Preserve Publisher's normalization for generated segments only.
    slug = _slugify(text=unquote(text), sep="-")
    return _segment(slug.encode("ascii", "ignore").decode("ascii"))


def _title(doc: PublicDocument) -> str:
    title = doc.note.metadata.get("title")
    if title is not None:
        if not isinstance(title, str) or not title.strip():
            raise RouteError("invalid_title")
        return title.strip()
    # Only use a leading heading. Later lines may be inside comments or code.
    heading = re.match(r"^#{1,6}[ \t]+([^\r\n]+)", doc.note.body.lstrip())
    if heading and "%%" not in heading[1]:
        return heading[1].strip()
    return PurePosixPath(doc.source_id).stem.replace("_", " ").title()


def _destination(
    doc: PublicDocument, title: str, folders: dict[PurePosixPath, str], directory_urls: bool
) -> str:
    path = PurePosixPath(doc.source_id)
    parts = []
    folder = PurePosixPath()
    for part in path.parent.parts:
        folder /= part
        parts.append(folders[folder] if folder in folders else _generated_slug(part))
    index = doc.is_folder_note or path.name.casefold() == "index.md"
    if not index:
        meta = doc.note.metadata
        parts.append(_segment(meta["slug"]) if "slug" in meta else _generated_slug(title))
    if index or directory_urls:
        parts.append("index.html")
    else:
        parts[-1] += ".html"
    return "/".join(parts)


def _redirect(value: object, urls: dict[str, str], redirects: dict[str, object]) -> str | None:
    if value is False or value is None:
        return None
    if (
        not isinstance(value, str)
        or not value
        or "\\" in value
        or any(c.isspace() or ord(c) < 32 for c in value)
    ):
        raise RouteError("invalid_redirect")
    if value in urls and value not in redirects:
        return urls[value]
    try:
        url = urlsplit(value)
        if url.scheme in ("https", "http") and url.hostname and url.username is None:
            return value
    except ValueError:
        pass
    raise RouteError("unresolved_redirect")


def plan_routes(
    documents: tuple[PublicDocument, ...], *, directory_urls: bool = True
) -> tuple[Route, ...]:
    """Plan a deterministic inventory. Missing and private redirect targets are indistinguishable."""
    public = sorted(
        (d for d in documents if d.note.decision(ancestor_denied=False).allowed),
        key=lambda doc: doc.source_id,
    )
    folders = {}
    pages = []
    for doc in public:
        meta = doc.note.metadata
        if doc.is_folder_note:
            parent = PurePosixPath(doc.source_id).parent
            if parent.parts and "slug" in meta:
                folders[parent] = _segment(meta["slug"])
            overview = meta.get("overview", bool(doc.note.body.strip()))
            if type(overview) is not bool:
                raise RouteError("invalid_overview")
            if not overview:
                continue
        pages.append(doc)

    urls: dict[str, str] = {}
    titles = {}
    redirects = {}
    destinations = set()
    for doc in pages:
        source = doc.source_id
        titles[source] = _title(doc)
        destination = _destination(doc, titles[source], folders, directory_urls)
        key = destination.casefold()
        if key in destinations or source in urls:
            raise RouteError("route_collision")
        destinations.add(key)
        if directory_urls:
            destination = destination.removesuffix("index.html")
        urls[source] = "/" + quote(destination)
        target = doc.note.metadata.get("redirect")
        if target is not None and target is not False:
            redirects[source] = target

    for path in destinations:
        if any(str(parent) in destinations for parent in PurePosixPath(path).parents):
            raise RouteError("route_collision")
    return tuple(
        Route(source, titles[source], url, _redirect(redirects.get(source), urls, redirects))
        for source, url in urls.items()
    )
