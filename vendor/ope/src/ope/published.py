"""Import the exact public Markdown inventory of ludwikc.net into OPE's render plan."""

import base64
import json
import posixpath
import re
from hashlib import sha256
from pathlib import Path

from .config import Project, local_path
from .core.frontmatter import parse_note
from .core.publication import Decision
from .core.routes import Route
from .core.transform import Edge, Plan, markdown_path
from .vault import VaultError

GROUPS = {
    "ksiazka": "Książka",
    "spoecznosc": "Społeczność",
    "mentoring": "Mentoring",
    "digital-garden": "Digital Garden",
    "blog": "Blog",
    "legal": "Informacje prawne",
}


def navigation(graph: Plan) -> list:
    groups: dict[str, list] = {}
    nav = []
    for route in sorted(graph.routes, key=lambda r: (r.url.count("/"), r.url)):
        if route.redirect:
            continue
        entry = {route.title: markdown_path(route.url)}
        group = route.url.split("/")[1]
        if group == "digital-garden" and route.url == "/digital-garden/digital-garden/":
            groups.setdefault(group, []).insert(0, entry)
        elif group in GROUPS:
            groups.setdefault(group, []).append(entry)
        else:
            nav.append(entry)
    return nav + [{label: groups[key]} for key, label in GROUPS.items() if key in groups]


def imported_plan(cfg: Project) -> tuple[Plan, dict[str, bytes]]:
    assert cfg.published_inventory
    inventory = json.loads(cfg.published_inventory.read_bytes())
    pages, routes, media, dates, edges = {}, {}, {}, {}, []
    texts = {}
    for name, digest in inventory.items():
        path = local_path(cfg.vault, name)
        if any(
            part.startswith(".") or part.casefold() in {*cfg.exclude, "templates", "_attachments"}
            for part in Path(name).parts
        ):
            raise VaultError("excluded_import")
        for parent in path.relative_to(cfg.vault).parents:
            if local_path(cfg.vault, str(parent / cfg.folder_note)).exists():
                raise VaultError("review_import_folder_policy")
        data = path.read_bytes()
        if sha256(data).hexdigest() != digest:
            raise VaultError("published_revision_changed")
        if name.startswith("media/") and name.endswith(".png"):
            media[name] = data
            continue
        note = parse_note(data.decode())
        if not name.endswith(".md") or note.decision(ancestor_denied=False) != Decision.MISSING:
            raise VaultError("invalid_import")
        url = "/" + (
            name[:-8]
            if name.endswith("/index.md") or name == "index.md"
            else name.removesuffix(".md").replace("blog/posts/", "blog/") + "/"
        )
        routes[name] = Route(name, str(note.metadata["title"]), url)
        texts[name] = data.decode()
        if date := note.metadata.get("date"):
            dates[url] = str(date)[:10]

    for name, text in texts.items():
        dest = markdown_path(routes[name].url)

        def link(match: re.Match, name: str = name, dest: str = dest) -> str:
            source = posixpath.normpath(posixpath.join(posixpath.dirname(name), match[1]))
            if source in routes:
                edges.append(Edge(name, source, "", "", None))
                target = markdown_path(routes[source].url)
            elif source in media:
                target = source
            else:
                raise VaultError("unresolved_import")
            return "](" + posixpath.relpath(target, posixpath.dirname(dest)) + ")"

        # Resolve original file links against the directory URLs used in staging.
        text = text.replace("![Websites](websites.md)", "[Websites](websites.md)")
        text = re.sub(r"\]\(([\w./-]+\.(?:md|png))\)", link, text)
        if name == "legal/terms.md":
            for key, slug in (
                ("en", "terms-and-conditions-of-the-online-store"),
                ("pl", "regulamin-sklepu-internetowego"),
                ("de", "allgemeine-geschaftsbedingungen-des-online-shops"),
            ):
                text = text.replace(f"](#{key})", f"](#{slug})")
        if name == "legal/cookies.md":
            for key, slug in (
                ("en", "cookie-policy"),
                ("pl", "polski-polityka-plikow-cookie"),
                ("de", "deutsch-cookie-richtlinie"),
            ):
                text = text.replace(f"](#{key})", f"](#{slug})")

        def image(match: re.Match, dest: str = dest) -> str:
            data = base64.b64decode(match[1], validate=True)
            if not data.startswith(b"\x89PNG\r\n\x1a\n"):
                raise VaultError("invalid_import_image")
            target = "media/" + sha256(data).hexdigest() + ".png"
            media[target] = data
            return posixpath.relpath(target, posixpath.dirname(dest))

        text = re.sub(r"<data:image/png;base64,([A-Za-z0-9+/=]+)>", image, text)
        pages[dest] = text

    # Directory overviews remain useful when opened without the navigation drawer.
    for folder, index in (
        ("digital-garden", "digital-garden/digital-garden.md"),
        ("legal", "legal/index.md"),
    ):
        if index not in routes:
            continue
        page = markdown_path(routes[index].url)
        pages[page] += "\n\n"
        for name, route in routes.items():
            if name.startswith(folder + "/") and name != index:
                href = posixpath.relpath(markdown_path(route.url), posixpath.dirname(page))
                pages[page] += f"- [{route.title}]({href})\n"
                edges.append(Edge(index, name, "", "", None))

    posts = sorted(
        (n for n in routes if n.startswith("blog/posts/")),
        key=lambda n: dates[routes[n].url],
        reverse=True,
    )
    if posts:
        pages["blog/index.md"] += "\n\n"
    for year in sorted({dates[routes[n].url][:4] for n in posts}, reverse=True):
        url = f"/blog/archive/{year}/"
        archive = markdown_path(url)
        routes[archive] = Route(archive, f"Archiwum {year}", url)
        pages[archive] = f"# Archiwum {year}\n\n"
        for name in posts:
            post = routes[name]
            stamp = dates[post.url]
            if stamp.startswith(year):
                for page in ("blog/index.md", archive):
                    href = posixpath.relpath(markdown_path(post.url), posixpath.dirname(page))
                    pages[page] += f"- {stamp} · [{post.title}]({href})\n"
                    edges.append(Edge(page, name, "", "", None))
    return Plan(pages, tuple(routes.values()), tuple(edges), (), dates), media


def homepage(data: dict, graph: Plan) -> dict:
    from urllib.parse import urlsplit

    if data.get("layout") not in {"founder", "developer", "writer"}:
        raise VaultError("invalid_home_layout")
    for field in ("author", "headline", "accent", "intro", "action", "url", "section"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            raise VaultError("missing_home_field")
    links = data.get("links")
    if not isinstance(links, list) or not links:
        raise VaultError("missing_home_links")
    routes = {route.url for route in graph.routes if not route.redirect}
    for item in [data, *links]:
        if item is not data and not all(
            isinstance(item.get(k), str) and item[k].strip() for k in ("title", "detail", "url")
        ):
            raise VaultError("invalid_home_link")
        url = item["url"]
        parsed = urlsplit(url)
        if url not in routes and not (
            url.startswith("https://")
            and parsed.hostname
            and not parsed.username
            and not parsed.password
        ):
            raise VaultError("invalid_home_url")
    return data
