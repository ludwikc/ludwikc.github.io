"""A subprocess adapter. Zensical receives an isolated, public-only project."""

import html
import json
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from xml.etree import ElementTree as ET

import tomli_w
from bs4 import BeautifulSoup

from .config import Project
from .core.transform import markdown_path
from .pipeline import Snapshot, plan, promote


class RenderError(ValueError):
    pass


def executable() -> str:
    local = Path(sys.executable).parent / "zensical"
    binary = str(local) if local.is_file() else shutil.which("zensical")
    if not binary:
        raise RenderError("missing_zensical")
    return binary


def _configuration(cfg: Project, snapshot: Snapshot, root: Path) -> dict:
    theme: dict = {"font": False}
    plugins: dict = {"callouts": {}, "search": {}}
    extra: dict = {}
    if cfg.renderer_config.exists():
        settings = tomllib.loads(cfg.renderer_config.read_text(encoding="utf-8"))
        options = settings.get("project", {})
        if (
            not isinstance(options, dict)
            or settings.keys() - {"project"}
            or options.keys() - {"theme", "plugins", "extra"}
        ):
            raise RenderError("unsupported_settings")
        extra = options.get("extra", {})
        if (
            not isinstance(extra, dict)
            or extra.keys() - {"generator"}
            or not isinstance(extra.get("generator", True), bool)
        ):
            raise RenderError("unsupported_settings")
        appearance = options.get("theme", {})
        if not isinstance(appearance, dict) or appearance.keys() - {
            "language",
            "palette",
            "variant",
            "features",
            "font",
        }:
            raise RenderError("unsupported_theme")
        theme.update(appearance)
        for key, values in options.get("plugins", {}).items():
            allowed = {
                "minify": {"minify_html", "minify_inline_css", "minify_inline_js"},
                "social": {"cards"},
            }
            if (
                key not in allowed
                or not isinstance(values, dict)
                or values.keys() - allowed[key]
                or not all(type(v) is bool for v in values.values())
            ):
                raise RenderError("unsupported_plugin")
            plugins[key] = values
    nav = [
        {r.title: markdown_path(r.url)}
        for r in sorted(snapshot.graph.routes, key=lambda r: r.url)
        if not r.redirect
    ]
    if cfg.published_inventory:
        from .published import navigation

        nav = navigation(snapshot.graph)
    if cfg.theme:
        home_file = cfg.root / "home.toml"
        if home_file.is_file():
            from .published import homepage

            extra["home"] = homepage(tomllib.loads(home_file.read_text()), snapshot.graph)
    project: dict = {
        "site_name": cfg.name,
        "site_url": cfg.url,
        "docs_dir": "docs",
        "site_dir": "public",
        "use_directory_urls": cfg.directory_urls,
        "theme": theme,
        "plugins": plugins,
        "nav": nav,
    }
    if extra:
        project["extra"] = extra
    if cfg.theme:
        # Trusted, operator-provided templates have no access to the source vault.
        for file in sorted(cfg.theme.iterdir()):
            if (
                file.is_symlink()
                or not file.is_file()
                or file.suffix not in (".html", ".css", ".js", ".woff2", ".svg")
            ):
                raise RenderError("unsupported_theme_file")
            if file.suffix == ".html":
                target = root / "overrides" / file.name
                theme["custom_dir"] = "overrides"
            else:
                target = root / "docs" / "brand" / file.name
                if file.suffix in (".css", ".js"):
                    key = "extra_css" if file.suffix == ".css" else "extra_javascript"
                    project.setdefault(key, []).append("brand/" + file.name)
            target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(file, target)
    return {"project": project}


def _dest(url: str) -> str:
    return unquote(url.lstrip("/")) + ("index.html" if url.endswith("/") else "")


def _redirects(root: Path, snapshot: Snapshot, cfg: Project) -> None:
    for route in snapshot.graph.routes:
        if route.redirect:
            target = html.escape(urljoin(cfg.url, route.redirect.lstrip("/")), quote=True)
            page = root / _dest(route.url)
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(
                f'<!doctype html><meta charset="utf-8"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url={target}"><link rel="canonical" href="{target}"><a href="{target}">Continue</a>',
                encoding="utf-8",
            )


def _social(root: Path, snapshot: Snapshot, cfg: Project) -> None:
    """Fill missing sharing tags when native cards are disabled."""
    for route in snapshot.graph.routes:
        if route.redirect:
            continue
        file = root / _dest(route.url)
        text = file.read_text(encoding="utf-8")
        soup = BeautifulSoup(text, "html.parser")
        description = soup.find("meta", attrs={"name": "description"})
        title = f"{route.title} - {cfg.name}"
        fields = {
            "og:title": title,
            "og:type": "article",
            "og:site_name": cfg.name,
            "og:url": urljoin(cfg.url, route.url.lstrip("/")),
            "twitter:card": "summary",
            "twitter:title": title,
        }
        if description:
            fields["og:description"] = fields["twitter:description"] = str(
                description.get("content", "")
            )
        tags = ""
        for prop, value in fields.items():
            if not soup.find("meta", attrs={"property": prop}) and not soup.find(
                "meta", attrs={"name": prop}
            ):
                attr = "property" if prop.startswith("og:") else "name"
                tags += f'<meta {attr}="{prop}" content="{html.escape(value, quote=True)}">'
        file.write_text(text.replace("</head>", tags + "</head>", 1), encoding="utf-8")


def _dates(root: Path, snapshot: Snapshot, cfg: Project) -> None:
    if not snapshot.graph.last_modified:
        return
    dates = {
        unquote(urljoin(cfg.url, url.lstrip("/"))): stamp
        for url, stamp in snapshot.graph.last_modified.items()
    }
    file = root / "sitemap.xml"
    tree = ET.parse(file)
    namespace = "http://www.sitemaps.org/schemas/sitemap/0.9"
    for entry in tree.findall("{*}url"):
        location = unquote(entry.findtext("{*}loc") or "")
        if location in dates:
            tag = entry.find("{*}lastmod")
            if tag is None:
                tag = ET.SubElement(entry, f"{{{namespace}}}lastmod")
            tag.text = dates[location]
    tree.write(file, encoding="utf-8", xml_declaration=True, default_namespace=namespace)


def validate(root: Path, snapshot: Snapshot, cfg: Project) -> None:
    pages = {_dest(r.url) for r in snapshot.graph.routes}
    paths = {f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file()}
    if not pages <= paths or not {"sitemap.xml", "search.json"} <= paths:
        raise RenderError("missing_output")
    for path in paths - pages - {"404.html", "sitemap.xml", "search.json"} - snapshot.media.keys():
        if not path.startswith(("assets/", "brand/")) or path.endswith((".html", ".md")):
            raise RenderError("unexpected_output")
    for name, data in snapshot.media.items():
        if name not in paths or (root / name).read_bytes() != data:
            raise RenderError("missing_asset")
    search = json.loads((root / "search.json").read_bytes())["items"]
    for entry in search:
        if _dest("/" + entry["location"].split("#")[0].lstrip("/")) not in pages:
            raise RenderError("unexpected_search_result")
    urls = {
        unquote(urljoin(cfg.url, r.url.lstrip("/")))
        for r in snapshot.graph.routes
        if not r.redirect
    }
    locations = {
        unquote(loc.text or "") for loc in ET.parse(root / "sitemap.xml").findall(".//{*}loc")
    }
    if locations != urls:
        raise RenderError("sitemap_mismatch")
    anchors = {}
    references = []
    for path in pages:
        soup = BeautifulSoup((root / path).read_text(encoding="utf-8"), "html.parser")
        anchors[path] = {str(tag.get("id")) for tag in soup.select("[id]")}
        for tag in soup.select("article a[href], article img[src], main a[href], main img[src]"):
            href = str(tag.get("href") or tag.get("src") or "")
            parsed = urlsplit(href)
            if parsed.scheme in {"https", "http", "mailto"} and tag.name == "a":
                continue
            if parsed.scheme or parsed.netloc:
                raise RenderError("unsafe_link")
            dest = urlsplit(urljoin("https://local.invalid/" + path, href))
            references.append((_dest(dest.path), unquote(dest.fragment)))
    for target, fragment in references:
        if target not in paths or (fragment and fragment not in anchors.get(target, set())):
            raise RenderError("broken_output_link")


def build(cfg: Project) -> Snapshot:
    snapshot = plan(cfg)
    with tempfile.TemporaryDirectory(dir=cfg.root) as tmp:
        root = Path(tmp)
        snapshot.write(root)
        settings = _configuration(cfg, snapshot, root)
        (root / "zensical.toml").write_text(tomli_w.dumps(settings), encoding="utf-8")
        try:
            result = subprocess.run(
                [executable(), "build", "-f", "zensical.toml", "--clean", "--strict"],
                cwd=root,
                capture_output=True,
                timeout=180,
            )
        except subprocess.TimeoutExpired:
            raise RenderError("renderer_timeout") from None
        if result.returncode:
            raise RenderError("renderer_failed")
        site = root / "public"
        _redirects(site, snapshot, cfg)
        if "social" in settings["project"]["plugins"]:
            _social(site, snapshot, cfg)
        _dates(site, snapshot, cfg)
        validate(site, snapshot, cfg)
        if plan(cfg) != snapshot:
            raise RenderError("source_changed")
        promote(cfg, site, cfg.output)
    return snapshot
