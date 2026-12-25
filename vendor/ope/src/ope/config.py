"""Strict, project-relative configuration. Optional integrations are opt-in."""

import re
import tomllib
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from urllib.parse import urlsplit

from .vault import VaultError

_DEFAULTS = {
    "project": {"name": "My garden", "url": "https://example.invalid/"},
    "vault": {"path": "vault", "folder_note": "README.md", "exclude": []},
    "publication": {
        "property": "publish",
        "allow_published": False,
        "approvals": "",
        "published_inventory": "",
    },
    "obsidian": {"backlinks": True},
    "backlinks": {"title": "Referenced by"},
    "build": {"staging_dir": ".ope/staging", "output_dir": "site", "directory_urls": True},
    "renderer": {"type": "zensical", "config": "zensical.toml", "theme_dir": ""},
}


def local_path(root: Path, value: str) -> Path:
    relative = Path(value)
    if (
        not relative.parts
        or relative.is_absolute()
        or ".." in relative.parts
        or any(p.casefold() == ".git" for p in relative.parts)
    ):
        raise VaultError("unsafe_path")
    path = root / relative
    if any(p.is_symlink() for p in [path, *path.parents]):
        raise VaultError("unsafe_path")
    return path


@dataclass(frozen=True)
class Project:
    root: Path
    vault: Path
    stage: Path
    output: Path
    name: str
    url: str
    directory_urls: bool
    folder_note: str
    exclude: tuple[str, ...]
    backlinks: bool
    backlink_title: str
    approvals: Path | None
    property_name: str
    allow_published: bool
    renderer_config: Path
    theme: Path | None

    published_inventory: Path | None = None

    @classmethod
    def load(cls, path: Path) -> "Project":
        root = path.absolute().parent
        if path.is_symlink():
            raise VaultError("unsafe_path")
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        if data.keys() - _DEFAULTS.keys():
            raise ValueError("unknown_section")
        for section, defaults in _DEFAULTS.items():
            supplied = data.get(section, {})
            if not isinstance(supplied, dict) or any(
                k not in defaults or type(v) is not type(defaults[k]) for k, v in supplied.items()
            ):
                raise ValueError("invalid_option")
            data[section] = {**defaults, **supplied}
        project, vault, build, policy, renderer = (
            data[k] for k in ("project", "vault", "build", "publication", "renderer")
        )
        url = urlsplit(project["url"])
        if (
            url.scheme not in ("https", "http")
            or not url.hostname
            or url.username
            or url.query
            or url.fragment
        ):
            raise ValueError("invalid_site_url")
        if renderer["type"] != "zensical" or not re.fullmatch(r"[\w-]+", policy["property"]):
            raise ValueError("invalid_option")
        if any(not isinstance(p, str) or "/" in p for p in vault["exclude"]):
            raise ValueError("invalid_exclusion")
        source, stage, output, settings = (
            local_path(root, p)
            for p in (vault["path"], build["staging_dir"], build["output_dir"], renderer["config"])
        )
        theme = local_path(root, renderer["theme_dir"]) if renderer["theme_dir"] else None
        approvals = local_path(root, policy["approvals"]) if policy["approvals"] else None
        inventory = (
            local_path(root, policy["published_inventory"])
            if policy["published_inventory"]
            else None
        )
        roots = [source, stage, output, settings, path.absolute(), root / ".ope-state"]
        roots.extend(p for p in (theme, approvals, inventory) if p)
        if output == root / ".ope":
            raise VaultError("reserved_output")
        for a, b in combinations(roots, 2):
            left, right = Path(str(a).casefold()), Path(str(b).casefold())
            if left.is_relative_to(right) or right.is_relative_to(left):
                raise VaultError("overlap")
        return cls(
            root,
            source,
            stage,
            output,
            project["name"],
            project["url"].rstrip("/") + "/",
            build["directory_urls"],
            vault["folder_note"],
            tuple(vault["exclude"]),
            data["obsidian"]["backlinks"],
            data["backlinks"]["title"],
            approvals,
            policy["property"],
            policy["allow_published"],
            settings,
            theme,
            inventory,
        )
