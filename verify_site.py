"""Verify the personal site, including every public URL predating OPE."""

import json
from pathlib import Path
from xml.etree import ElementTree

from bs4 import BeautifulSoup
from ope.config import Project
from ope.pipeline import plan


def verify(root: Path) -> None:
    cfg = Project.load(Path("ope.toml"))
    graph = plan(cfg).graph
    assert Path("CNAME").read_text().strip() == "ludwikc.net"
    home = BeautifulSoup((root / "index.html").read_bytes(), "html.parser")
    assert home.select_one('link[rel="canonical"]')["href"] == cfg.url
    assert home.select_one(".cover") and "Witaj w moim" in home.article.get_text()
    urls = {
        node.text
        for node in ElementTree.parse(root / "sitemap.xml").findall(".//{*}loc")
    }
    assert urls == {cfg.url + r.url.lstrip("/") for r in graph.routes if not r.redirect}
    indexed = {
        item["location"].split("#")[0]
        for item in json.loads((root / "search.json").read_bytes())["items"]
    }
    for route in (
        "",
        "blog/",
        "digital-garden/mkdocs-install/",
        "ksiazka/lifehacker-vol1/",
    ):
        assert route in indexed, route
    for route in (
        "agents",
        "agent-setup",
        "guide",
        "privacy",
        "cli",
        "callouts",
        "evergreen",
    ):
        assert not (root / route).exists() and route + "/" not in indexed
    for path in root.rglob("*"):
        if path.is_file():
            assert path.suffix != ".md"
            data = path.read_bytes()
            for marker in (
                b"OPE_PRIVATE_SENTINEL",
                b"OPE_UNUSED_SENTINEL",
                b"Your knowledge. Your Agents.",
            ):
                assert marker not in data, path


if __name__ == "__main__":
    verify(Path("public"))
