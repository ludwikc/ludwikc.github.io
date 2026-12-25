"""Translate a conservative subset of Publisher settings without loading plugins."""

from pathlib import Path

import tomli_w

from .core.frontmatter import _read_header


def migrate(source: str) -> tuple[str, list[str]]:
    try:
        data = _read_header(source)
    except Exception:
        raise ValueError("invalid_migration_yaml") from None
    review = set()
    if data.keys() - {
        "site_name",
        "site_url",
        "docs_dir",
        "site_dir",
        "use_directory_urls",
        "plugins",
        "theme",
        "markdown_extensions",
    }:
        review.add("other_options")
    for option in ("theme", "markdown_extensions"):
        if option in data:
            review.add(option)

    def setting(key: str, default: str) -> str:
        value = data.get(key, default)
        if not isinstance(value, str):
            raise ValueError("invalid_setting")
        if key in ("docs_dir", "site_dir") and (
            not Path(value).parts or Path(value).is_absolute() or ".." in Path(value).parts
        ):
            raise ValueError("unsafe_migration_path")
        return value

    raw = data.get("plugins", [])
    if isinstance(raw, dict):
        raw = [{key: val} for key, val in raw.items()]
    if not isinstance(raw, list):
        raise ValueError("invalid_plugins")
    plugins = {}
    for item in raw:
        if isinstance(item, str):
            item = {item: {}}
        if not isinstance(item, dict) or len(item) != 1:
            raise ValueError("invalid_plugin")
        name, options = next(iter(item.items()))
        if name in plugins or (options is not None and not isinstance(options, dict)):
            raise ValueError("invalid_plugin")
        plugins[name] = options or {}
        if name not in ("search", "pub-meta", "pub-obsidian"):
            review.add(
                name
                if name in ("pub-blog", "pub-social", "pub-debugger", "pub-minifier")
                else "other_plugin"
            )
    meta = plugins.get("pub-meta", {})
    obs = plugins.get("pub-obsidian", {})
    publish = meta.get("publish", {})
    backlinks = obs.get("backlinks", {})
    if not isinstance(publish, dict) or not isinstance(backlinks, dict):
        raise ValueError("invalid_plugin")
    if meta.keys() - {"publish", "dir_meta_file"}:
        review.add("pub-meta.other")
    for key in publish.keys() - {"key_name"}:
        review.add(
            "pub-meta.publish."
            + (
                key
                if key in {"file_default", "dir_default", "search_in_draft", "search_in_hidden"}
                else "other"
            )
        )
    if obs.keys() - {"backlinks"} or backlinks.keys() - {"enabled"}:
        review.add("pub-obsidian.other")
    key = publish.get("key_name", "publish")
    folder = meta.get("dir_meta_file", "README.md")
    enabled = backlinks.get("enabled", True)
    directory = data.get("use_directory_urls", True)
    if (
        not isinstance(key, str)
        or folder not in ("README.md", "index.md")
        or type(enabled) is not bool
        or type(directory) is not bool
    ):
        raise ValueError("invalid_setting")
    if key != "publish":
        review.add("custom_publication_key")
    config = {
        "project": {
            "name": setting("site_name", "My garden"),
            "url": setting("site_url", "https://example.invalid/"),
        },
        "vault": {"path": setting("docs_dir", "docs"), "folder_note": folder},
        "publication": {"property": key, "allow_published": False},
        "obsidian": {"backlinks": enabled},
        "build": {"directory_urls": directory, "output_dir": setting("site_dir", "site")},
    }
    return tomli_w.dumps(config), sorted(review)
