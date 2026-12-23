"""Standalone CLI & HTTP server entrypoint for Symbiote Imagine (`python -m symbioteos.imagine_engine`)."""
from __future__ import annotations

import argparse
import http.server
import json
import secrets
import socketserver
from pathlib import Path
from typing import Any

from .http_api import handle_imagine_get, handle_imagine_post
from .pipeline import ImagineEngine


def _standalone_html(portal_dir: Path, session_token: str) -> bytes:
    css = (portal_dir / "imagine.css").read_text(encoding="utf-8") if (portal_dir / "imagine.css").is_file() else ""
    js = (portal_dir / "imagine.js").read_text(encoding="utf-8") if (portal_dir / "imagine.js").is_file() else ""
    tok = json.dumps(session_token)
    doc = (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'/>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'/>"
        "<title>Symbiote Imagine | Standalone Local Neural Image &amp; Video Studio</title>"
        "<style>"
        ":root{--bg:#050810;--panel:#0b1120;--border:rgba(148,163,184,0.16);--text:#e2e8f0;--muted:#94a3b8;--accent:#00f5c4;--mono:ui-monospace,Consolas,monospace;}"
        "*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font-family:system-ui,-apple-system,Segoe UI,sans-serif;}"
        f"{css}</style>"
        f"<script>(function(){{const _t={tok};const _f=window.fetch.bind(window);window.fetch=function(u,o){{"
        "const m=((o&&o.method)||'GET').toUpperCase();if(m!=='GET'&&m!=='HEAD'){const n=Object.assign({},o||{});"
        "const h=new Headers(n.headers);h.set('X-Symbiote-Token',_t);n.headers=h;return _f(u,n);}return _f(u,o);};})();</script>"
        "</head><body><section id='view-imagine' class='view active' style='display:block;min-height:100vh'></section>"
        f"<script>{js}</script>"
        "<script>if(window.SymbioteImagine)window.SymbioteImagine.mount('view-imagine',{standalone:true});</script>"
        "</body></html>"
    )
    return doc.encode("utf-8")


def serve_standalone(host: str = "127.0.0.1", port: int = 8799) -> None:
    engine = ImagineEngine()
    token = secrets.token_urlsafe(32)
    portal_dir = Path(__file__).resolve().parent.parent / "portal"

    class _Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            print(f"[SymbioteImagine] {self.address_string()} - {fmt % args}", flush=True)

        def do_GET(self) -> None:
            if self.path in ("/", "/index.html"):
                body = _standalone_html(portal_dir, token)
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if handle_imagine_get(self, engine, self.path):
                return
            self.send_error(404)

        def do_POST(self) -> None:
            if self.headers.get("X-Symbiote-Token") != token:
                self.send_error(403, "Invalid CSRF token")
                return
            ln = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(min(ln, 32 * 1024 * 1024)) if ln > 0 else b"{}"
            body = json.loads(raw.decode("utf-8", errors="replace") or "{}")
            if handle_imagine_post(self, engine, self.path, body):
                return
            self.send_error(404)

    class _Threaded(socketserver.ThreadingMixIn, http.server.HTTPServer):
        daemon_threads = True
        allow_reuse_address = True

    srv = _Threaded((host, int(port)), _Handler)
    print(f"[SymbioteImagine] Standalone Studio running at http://{host}:{port}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        engine.arbiter.stop_all_residents()
        srv.server_close()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="symbiote-imagine", description="Symbiote Imagine Local Neural Image & Video Studio")
    sub = ap.add_subparsers(dest="cmd")
    sp_s = sub.add_parser("serve", help="Run standalone Symbiote Imagine web studio")
    sp_s.add_argument("--host", default="127.0.0.1")
    sp_s.add_argument("--port", type=int, default=8799)
    sub.add_parser("status", help="Print Vulkan runtime, installed packs, and security audit JSON")
    args = ap.parse_args(argv)
    if args.cmd == "status":
        print(json.dumps(ImagineEngine().status_snapshot(), indent=2))
        return 0
    serve_standalone(host=getattr(args, "host", "127.0.0.1"), port=getattr(args, "port", 8799))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
