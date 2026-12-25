"""Smoke tests on the validated OPE demo, including non-HTML output."""

import json
from pathlib import Path
from xml.etree import ElementTree

from bs4 import BeautifulSoup


def verify(root: Path) -> None:
    origin = "https://ludwikc.net/"
    assert Path("CNAME").read_text().strip() == "ludwikc.net"
    home = BeautifulSoup((root / "index.html").read_bytes(), "html.parser")
    assert home.select_one('link[rel="canonical"]')["href"] == origin
    assert home.select_one("#demo .workbench")
    assert home.select_one('a[href="./guide/"]')
    routes = {"", "agents/", "guide/", "privacy/", "agent-setup/", "evergreen/",
              "attachments/", "backlinks/", "callouts/", "cli/"}
    sitemap = ElementTree.parse(root / "sitemap.xml")
    urls = {node.text for node in sitemap.findall(".//{*}loc")}
    index = json.loads((root / "search.json").read_bytes())
    indexed = {item["location"].split("#")[0] for item in index["items"]}
    for route in routes:
        assert origin + route in urls and route in indexed, route
    for path in root.rglob("*"):
        if path.is_file():
            assert path.suffix != ".md"
            data = path.read_bytes()
            for marker in (b"OPE_PRIVATE_SENTINEL", b"OPE_UNUSED_SENTINEL"):
                assert marker not in data, path


if __name__ == "__main__":
    verify(Path("public"))
