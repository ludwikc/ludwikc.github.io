"""Loopback preview of validated files only. No directory listing or raw vault access."""

import mimetypes
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from watchfiles import watch

from .config import Project
from .zensical import build


class Preview:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.generation = 0

    def refresh(self, path: Path) -> None:
        self.files = {}
        self.generation += 1
        cfg = Project.load(path)
        build(cfg)
        files = {}
        for file in cfg.output.rglob("*"):
            if file.is_file() and not file.is_symlink():
                files["/" + file.relative_to(cfg.output).as_posix()] = file.read_bytes()
        self.files = files
        self.generation += 1

    def response(self, path: str) -> tuple[int, str, bytes]:
        if path == "/__ope_revision":
            return 200, "text/plain", str(self.generation).encode()
        key = unquote(urlsplit(path).path)
        if key.endswith("/"):
            key += "index.html"
        if not self.files:
            code, data = 503, b"<p>Preview unavailable. Waiting for a valid build.</p>"
        elif key not in self.files:
            code, data = 404, self.files.get("/404.html", b"<p>Page not found.</p>")
        else:
            code, data = 200, self.files[key]
        mime = (
            (mimetypes.guess_type(key)[0] or "application/octet-stream")
            if code == 200
            else "text/html"
        )
        if mime == "text/html":
            reload = f"""<script>setInterval(async()=>{{try{{
            const r=await fetch('/__ope_revision',{{cache:'no-store'}});
            if(r.ok && (await r.text())!='{self.generation}') location.reload()
            }}catch{{}}}},1200)</script>"""
            data = (
                data.replace(b"</body>", reload.encode() + b"</body>")
                if b"</body>" in data
                else data + reload.encode()
            )
        return code, mime, data


def serve(path: Path, port: int) -> None:
    preview = Preview()
    cfg = Project.load(path)
    preview.refresh(path)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.headers.get("Host") not in {f"localhost:{port}", f"127.0.0.1:{port}"}:
                self.send_error(403)
                return
            status, mime, data = preview.response(self.path)
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format: str, *args: object) -> None:
            pass

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Preview on http://127.0.0.1:{port}/", flush=True)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        watched = [cfg.vault, path] + [
            p
            for p in (
                cfg.approvals,
                cfg.theme,
                cfg.renderer_config,
                cfg.published_inventory,
                cfg.root / "home.toml",
            )
            if p and p.exists()
        ]
        try:
            for _ in watch(*watched, debounce=300, watch_filter=None):
                try:
                    preview.refresh(path)
                    print("Preview rebuilt.", flush=True)
                except Exception:
                    print("Preview paused. Run ope check for details.", flush=True)
        finally:
            server.shutdown()
