"""Read-only POSIX discovery. All source opens are relative to pinned directories."""

import os
import stat
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
from pathlib import Path

from .core.document import PublicDocument
from .core.frontmatter import Note, parse_note
from .core.publication import Decision

_EXCLUDED = {"private", "templates", "_templates", "_attachments"}


class VaultError(ValueError):
    """Only a stable code is safe to show in a diagnostic."""


@contextmanager
def _directory(name: str, parent: int | None = None) -> Iterator[int]:
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


@dataclass(frozen=True)
class _Policy:
    approvals: Mapping[str, str] | None
    key: str
    legacy: bool


def _read_note(parent: int, name: str, prefix: str, policy: _Policy) -> tuple[Note, Decision]:
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise VaultError("unsafe_path")
        data = stream.read()
        if os.fstat(fd).st_ctime_ns != before.st_ctime_ns:
            raise VaultError("source_changed")
    note = parse_note(data.decode("utf-8"))
    original = note.decision(ancestor_denied=False)
    if note.valid and policy.key != "publish":
        if original not in (Decision.MISSING, Decision.OPTED_IN):
            return note, original
        note.metadata["publish"] = note.metadata.get(policy.key, False)
    if policy.legacy and note.metadata.get("publish") == "published":
        note.metadata["publish"] = True
    decision = note.decision(ancestor_denied=False)
    if policy.approvals is not None:
        decision = decision.with_authorization(
            policy.approvals.get(prefix + name) == sha256(data).hexdigest()
        )
    return note, decision


def _walk(
    fd: int, prefix: str, marker: str, excluded: set[str], policy: _Policy
) -> Iterator[PublicDocument]:
    changed = os.fstat(fd).st_ctime_ns
    children = []
    notes = []
    for name in sorted(os.listdir(fd)):
        if name.startswith(".") or name.casefold() in excluded:
            continue
        mode = os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode
        if stat.S_ISLNK(mode):
            raise VaultError("unsafe_path")
        if stat.S_ISDIR(mode):
            children.append(name)
        elif name.casefold().endswith(".md"):
            if not stat.S_ISREG(mode):
                raise VaultError("unsafe_path")
            notes.append(name)

    markers = [name for name in notes if name.casefold() == marker.casefold()]
    if len(markers) > 1:
        raise VaultError("ambiguous_folder_note")
    if markers:
        marker_name = markers[0]
        folder, decision = _read_note(fd, marker_name, prefix, policy)
        if decision not in (Decision.MISSING, Decision.OPTED_IN):
            return  # Prune the entire subtree before reading any child notes.
        if decision.allowed:
            yield PublicDocument(prefix + marker_name, folder, is_folder_note=True)
        notes.remove(marker_name)
    for name in notes:
        note, decision = _read_note(fd, name, prefix, policy)
        if decision.allowed:
            yield PublicDocument(prefix + name, note)
    for name in children:
        with _directory(name, fd) as child:
            yield from _walk(child, prefix + name + "/", marker, excluded, policy)
    if os.fstat(fd).st_ctime_ns != changed:
        raise VaultError("source_changed")


def discover(
    vault: Path,
    *,
    folder_note: str = "README.md",
    exclude: tuple[str, ...] = (),
    staging_dir: Path | None = None,
    output_dir: Path | None = None,
    approved_revisions: Mapping[str, str] | None = None,
    property_name: str = "publish",
    allow_published: bool = False,
) -> tuple[PublicDocument, ...]:
    """Collect eligible Markdown. Pass a trusted path-to-SHA256 map for agent-written vaults.

    An empty map permits no revisions. None selects front matter policy alone.
    """
    if folder_note not in {"README.md", "index.md"}:
        raise VaultError("invalid_folder_note")
    if os.name != "posix":
        raise VaultError("unsupported_platform")
    try:
        roots = [p.absolute() for p in (vault, staging_dir, output_dir) if p is not None]
        for root in roots:
            if ".." in root.parts or any(p.is_symlink() for p in (root, *root.parents)):
                raise VaultError("unsafe_path")
        for a, b in combinations(roots, 2):
            # Also reject case-only aliases on case-insensitive filesystems.
            left, right = Path(str(a).casefold()), Path(str(b).casefold())
            if left.is_relative_to(right) or right.is_relative_to(left):
                raise VaultError("overlap")
        excluded = _EXCLUDED.union(name.casefold() for name in exclude)
        with _directory(str(roots[0])) as fd:
            return tuple(
                sorted(
                    _walk(
                        fd,
                        "",
                        folder_note,
                        excluded,
                        _Policy(approved_revisions, property_name, allow_published),
                    ),
                    key=lambda d: d.source_id,
                )
            )
    except (OSError, UnicodeError):
        raise VaultError("unreadable") from None
