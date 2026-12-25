"""Preserve published URLs from the last production tree alongside the OPE demo."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

from verify_site import verify

BASE = "4eb64b29cbc3295ff6140e601d518fcdd598299a"
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
ORIGIN = "https://ludwikc.net/"


def build_archive(root: Path) -> Path:
    # Only use previously deployed Git blobs, never a local Obsidian directory.
    subprocess.run(
        [str(Path(sys.executable).with_name("zensical")), "build", "-f", "mkdocs.yml",
         "--clean"], cwd=root, check=True
    )
    return root / "site"


def combine(archive: Path, pages: Path) -> None:
    shutil.copytree("public", pages, ignore=shutil.ignore_patterns(".DS_Store"))
    ET.register_namespace("", NS)
    sitemap = ET.parse(pages / "sitemap.xml")
    old = ET.parse(archive / "sitemap.xml").getroot()
    routes = set()
    for entry in old:
        url = entry.findtext(f"{{{NS}}}loc")
        if url == ORIGIN:
            continue
        assert url and url.startswith(ORIGIN)
        route = url.removeprefix(ORIGIN)
        target = pages / route / "index.html"
        assert not target.exists() and ".." not in Path(route).parts
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(archive / route / "index.html", target)
        sitemap.getroot().append(entry)
        routes.add(route)
    assert len(routes) == 31
    sitemap.write(pages / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    index = json.loads((pages / "search.json").read_bytes())
    previous = json.loads((archive / "search.json").read_bytes())
    assert index["config"] == previous["config"]
    index["items"].extend(item for item in previous["items"]
                          if item["location"].split("#")[0] in routes)
    (pages / "search.json").write_text(json.dumps(index, ensure_ascii=False))
    for folder in ("assets", "media"):
        for source in (archive / folder).rglob("*"):
            if source.is_file() and source.name != ".DS_Store":
                dest = pages / source.relative_to(archive)
                assert not dest.exists() or dest.read_bytes() == source.read_bytes()
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, dest)
    shutil.copyfile("CNAME", pages / "CNAME")
    (pages / ".nojekyll").touch()
    verify(pages)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        checkout = Path(tmp) / "archive"
        subprocess.run(["git", "worktree", "add", "--detach", checkout, BASE], check=True)
        try:
            combine(build_archive(checkout), Path("pages"))
        finally:
            subprocess.run(["git", "worktree", "remove", checkout], check=True)
