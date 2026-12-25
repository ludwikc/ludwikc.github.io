"""Only explicitly referenced files under the dedicated attachments directory."""

import os
import re
import stat
from collections.abc import Mapping
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image

from .core.transform import ContentError
from .vault import _directory

_LIMIT = 20 * 1024 * 1024


def _svg(data: bytes) -> bytes:
    text = data.decode("utf-8")
    if "<!" in text or "<?" in text:
        raise ContentError("unsafe_svg")
    root = ET.fromstring(text)
    namespace = "{http://www.w3.org/2000/svg}"
    if root.tag != namespace + "svg":
        raise ContentError("unsafe_svg")
    for node in root.iter():
        if node.tag not in {
            namespace + k
            for k in (
                "svg",
                "g",
                "rect",
                "circle",
                "path",
                "line",
                "ellipse",
                "polygon",
                "polyline",
            )
        }:
            raise ContentError("unsafe_svg")
        for key, value in node.attrib.items():
            if key not in {
                "width",
                "height",
                "viewBox",
                "fill",
                "stroke",
                "stroke-width",
                "d",
                "points",
                "r",
                "rx",
                "ry",
                "cx",
                "cy",
                "x",
                "y",
                "x1",
                "x2",
                "y1",
                "y2",
            } or not re.fullmatch(r"[-a-zA-Z0-9., #%]+", value):
                raise ContentError("unsafe_svg")
        if (node.text or "").strip() or (node.tail or "").strip():
            raise ContentError("unsafe_svg")
    return ET.tostring(root, encoding="utf-8")


def _sanitize(data: bytes, suffix: str) -> bytes:
    if suffix == ".svg":
        return _svg(data)
    if suffix in (".txt", ".csv"):
        data.decode("utf-8")
        if b"\x00" in data or b"<" in data:
            raise ContentError("unsafe_text")
        return data
    fmt = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}[suffix]
    with Image.open(BytesIO(data), formats=[fmt]) as im:
        if im.width * im.height > 24_000_000 or getattr(im, "n_frames", 1) != 1:
            raise ContentError("image_limit")
        out = BytesIO()
        pixels = im.convert("RGB" if fmt == "JPEG" else "RGBA")
        pixels.info.clear()
        pixels.save(out, format=fmt)
        return out.getvalue()


def read_asset(vault: Path, relative: str, *, approvals: Mapping[str, str] | None = None) -> bytes:
    parts = relative.split("/")
    if parts[0] != "_attachments" or len(parts) < 2 or any(p in {"", ".", ".."} for p in parts):
        raise ContentError("invalid_asset")
    try:
        with ExitStack() as stack:
            parent = stack.enter_context(_directory(str(vault)))
            for name in parts[:-1]:
                parent = stack.enter_context(_directory(name, parent))
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(fd)
                if info.st_nlink != 1 or not stat.S_ISREG(info.st_mode) or info.st_size > _LIMIT:
                    raise ContentError("unsafe_asset")
                data = stream.read(_LIMIT + 1)
                if len(data) != info.st_size or os.fstat(fd).st_ctime_ns != info.st_ctime_ns:
                    raise ContentError("source_changed")
        if approvals is not None and approvals.get(relative) != sha256(data).hexdigest():
            raise ContentError("asset_authorization_required")
        return _sanitize(data, Path(relative).suffix.lower())
    except (OSError, UnicodeError, ET.ParseError, Image.DecompressionBombError):
        raise ContentError("unreadable_asset") from None
