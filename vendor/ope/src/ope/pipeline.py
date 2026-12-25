"""Build fresh snapshots, retaining only an inventory outside the public tree."""

import json
import shutil
import tempfile
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from .assets import read_asset
from .config import Project, local_path
from .core.transform import Plan, compile_notes
from .vault import VaultError, discover


@dataclass(frozen=True)
class Snapshot:
    graph: Plan
    media: dict[str, bytes]

    def summary(self) -> dict[str, int]:
        return {
            "pages": len(self.graph.pages),
            "links": len(self.graph.edges),
            "assets": len(self.media),
            "redirects": sum(bool(r.redirect) for r in self.graph.routes),
        }

    def write(self, root: Path) -> None:
        files = {path: text.encode() for path, text in self.graph.pages.items()}
        for name, data in {**files, **self.media}.items():
            target = local_path(root / "docs", name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        manifest = {
            "routes": [r.url for r in self.graph.routes],
            "assets": sorted(self.media),
            "counts": self.summary(),
        }
        (root / "manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


def plan(cfg: Project) -> Snapshot:
    approvals = None
    if cfg.approvals:
        approvals = json.loads(cfg.approvals.read_text(encoding="utf-8"))
        if not isinstance(approvals, dict):
            raise VaultError("invalid_approvals")
    documents = discover(
        cfg.vault,
        folder_note=cfg.folder_note,
        exclude=cfg.exclude,
        staging_dir=cfg.stage,
        output_dir=cfg.output,
        approved_revisions=approvals,
        property_name=cfg.property_name,
        allow_published=cfg.allow_published,
    )
    if cfg.published_inventory:
        from .published import imported_plan

        graph, media = imported_plan(cfg)
    else:
        graph, media = Plan({}, (), (), (), {}), {}
    if not documents and graph.pages:
        return Snapshot(graph, media)
    new = compile_notes(
        documents,
        directory_urls=cfg.directory_urls,
        backlinks=cfg.backlinks,
        backlink_title=cfg.backlink_title,
    )
    if graph.pages.keys() & new.pages.keys() or {r.url for r in graph.routes} & {
        r.url for r in new.routes
    }:
        raise VaultError("route_collision")
    graph = Plan(
        graph.pages | new.pages,
        graph.routes + new.routes,
        graph.edges + new.edges,
        new.assets,
        graph.last_modified | new.last_modified,
    )
    extra = {
        "media/" + name.split("/", 1)[1]: read_asset(cfg.vault, name, approvals=approvals)
        for name in graph.assets
    }
    if media.keys() & extra.keys():
        raise VaultError("asset_collision")
    return Snapshot(graph, media | extra)


def _inventory(root: Path) -> str:
    if root.is_symlink() or not root.is_dir():
        raise VaultError("unsafe_output")
    hashes = {}
    for file in sorted(root.rglob("*")):
        if file.is_symlink() or not (file.is_file() or file.is_dir()):
            raise VaultError("unsafe_output")
        hashes[file.relative_to(root).as_posix()] = (
            sha256(file.read_bytes()).hexdigest() if file.is_file() else None
        )
    return json.dumps(hashes, sort_keys=True)


def _receipt(cfg: Project, dest: Path) -> Path:
    return local_path(cfg.root, ".ope-state/" + sha256(str(dest).encode()).hexdigest() + ".json")


def _check(cfg: Project, dest: Path) -> Path:
    local_path(cfg.root, str(dest.relative_to(cfg.root)))
    receipt = _receipt(cfg, dest)
    if dest.exists() and (not receipt.is_file() or receipt.read_text() != _inventory(dest)):
        raise VaultError("unowned_or_modified_output")
    return receipt


def promote(cfg: Project, candidate: Path, dest: Path) -> None:
    receipt = _check(cfg, dest)
    inventory = _inventory(candidate)
    receipt.parent.mkdir(exist_ok=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cfg.root) as tmp:
        backup = Path(tmp) / "previous"
        state = Path(tmp) / "receipt"
        state.write_text(inventory)
        if dest.exists():
            dest.rename(backup)
        try:
            candidate.rename(dest)
            state.replace(receipt)
        except OSError:
            if dest.exists():
                dest.rename(candidate)
            if backup.exists():
                backup.rename(dest)
            raise


def prepare(cfg: Project) -> Snapshot:
    snapshot = plan(cfg)
    with tempfile.TemporaryDirectory(dir=cfg.root) as tmp:
        candidate = Path(tmp) / "stage"
        snapshot.write(candidate)
        if plan(cfg) != snapshot:
            raise VaultError("source_changed")
        promote(cfg, candidate, cfg.stage)
    return snapshot


def clean(cfg: Project) -> None:
    checked = [(dest, _check(cfg, dest)) for dest in (cfg.stage, cfg.output)]
    for dest, receipt in checked:
        if dest.exists():
            shutil.rmtree(dest)
        receipt.unlink(missing_ok=True)
