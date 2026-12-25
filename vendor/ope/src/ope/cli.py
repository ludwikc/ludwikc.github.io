"""Local publishing and agent commands with stable JSON responses."""

import argparse
import json
import re
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from .agent import check_draft, compose_draft
from .config import Project, local_path
from .migration import migrate
from .pipeline import clean, plan, prepare
from .preview import serve
from .zensical import build

_COMMANDS = {
    "init": "Create a project without modifying existing vault files",
    "draft": "Compose private Markdown from title and body JSON on stdin",
    "preflight": "Inspect Markdown from stdin without publication authority",
    "check": "Validate the selected graph and attachments in memory",
    "status": "Count eligible pages, links and attachments",
    "graph": "List public URL relationships",
    "prepare": "Generate the public Markdown snapshot",
    "build": "Build and verify a searchable static website",
    "serve": "Watch files and serve validated builds on loopback",
    "migrate": "Propose a configuration from a Publisher YAML file",
    "clean": "Remove unmodified OPE output generations",
    "doctor": "Report the local Python and renderer versions",
}


def _init(path: Path) -> dict:
    root = path.absolute().parent
    if path.exists() or path.is_symlink():
        raise ValueError("config_exists")
    vault = local_path(root, "vault")
    if not vault.exists():
        vault.mkdir()
        (vault / "index.md").write_text(
            "---\ntitle: Welcome\npublish: true\n---\n# Welcome\n\nYour first public note.\n",
            encoding="utf-8",
        )
    with path.open("x", encoding="utf-8") as file:
        file.write(
            '[project]\nname = "My garden"\nurl = "https://example.invalid/"\n\n[vault]\npath = "vault"\n\n[publication]\nproperty = "publish"\nallow_published = false\n'
        )
    return {"initialized": True}


def _execute(args: argparse.Namespace) -> dict:
    cmd = args.command
    if cmd == "init":
        return _init(args.config)
    if cmd == "doctor":
        try:
            renderer = version("zensical")
        except PackageNotFoundError:
            renderer = None
        return {
            "python": sys.version.split()[0],
            "zensical": renderer,
            "ope": version("open-publishing-engine"),
        }
    if cmd == "migrate":
        proposal, review = migrate(args.source.read_text(encoding="utf-8"))
        return {"toml": proposal, "review": review}
    if cmd == "draft":
        data = json.load(sys.stdin)
        if (
            not isinstance(data, dict)
            or set(data) != {"title", "body"}
            or not all(isinstance(s, str) for s in data.values())
        ):
            raise ValueError("invalid_draft")
        return {"markdown": compose_draft(title=data["title"], body=data["body"])}
    if cmd == "preflight":
        # Syntax-only preflight never supplies an affirmative authorization.
        return check_draft(sys.stdin.read(), ancestor_denied=False).as_dict()
    cfg = Project.load(args.config)
    if cmd == "serve":
        if not 1 <= args.port <= 65535:
            raise ValueError("invalid_port")
        serve(args.config, args.port)
        return {}
    if cmd == "clean":
        clean(cfg)
        return {"cleaned": True}
    result = {"prepare": prepare, "build": build}.get(cmd, plan)(cfg)
    if cmd == "graph":
        urls = {r.source_id: r.url for r in result.graph.routes}
        return {
            "nodes": list(urls.values()),
            "edges": [
                {"from": urls[e.source], "to": urls[e.target], "heading": e.fragment}
                for e in result.graph.edges
            ],
        }
    return result.summary()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ope", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, purpose in _COMMANDS.items():
        cmd = commands.add_parser(name, help=purpose)
        cmd.add_argument("-f", "--config", type=Path, default=Path("ope.toml"))
        if name != "serve":
            cmd.add_argument("--json", action="store_true")
        if name == "migrate":
            cmd.add_argument("--from", type=Path, dest="source", required=True)
        if name == "serve":
            cmd.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    try:
        data = {"ok": True, **_execute(args)}
    except KeyboardInterrupt:
        return 130
    except (ValueError, OSError, KeyError, TypeError) as error:
        code = str(error)
        if not re.fullmatch("[a-z_]+", code):
            code = "invalid_input" if not isinstance(error, OSError) else "io_error"
        data = {"ok": False, "error": code}
    if getattr(args, "json", False):
        print(json.dumps(data, ensure_ascii=False, sort_keys=True))
    elif not data["ok"]:
        print(f"OPE failed ({data['error']})", file=sys.stderr)
    elif "markdown" in data:
        print(data["markdown"], end="")
    elif "toml" in data:
        print(data["toml"], end="")
        if data["review"]:
            print("Review " + ", ".join(data["review"]), file=sys.stderr)
    else:
        print("  ".join(f"{key}={value}" for key, value in data.items()))
    return 0 if data["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
