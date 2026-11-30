"""Servidor web local para visualizar y sincronizar tu Book Wrapped desde Notion."""

from __future__ import annotations

import argparse
import json
import mimetypes
import threading
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from analytics import available_years, compute_wrapped
from notion_sync import load_cached_library, sync_from_notion

PROJECT_DIR = Path(__file__).resolve().parent
WEB_DIR = PROJECT_DIR / "public"
OUTPUT_DIR = PROJECT_DIR / "output"

_SYNC_LOCK = threading.Lock()


def _get_or_sync_library() -> dict[str, Any]:
    library = load_cached_library()
    if library is not None:
        return library
    with _SYNC_LOCK:
        library = load_cached_library()
        if library is not None:
            return library
        return sync_from_notion()


def build_standalone_html(wrapped_data: dict[str, Any]) -> str:
    """Genera un HTML autocontenido con estilos, scripts y datos incrustados."""
    index_html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    styles_css = (WEB_DIR / "styles.css").read_text(encoding="utf-8")
    app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

    embedded_payload = json.dumps(wrapped_data, ensure_ascii=False).replace("</", "<\\/")
    inline_script = f"<script>window.__EMBEDDED_WRAPPED__ = {embedded_payload};</script>"

    html = index_html.replace(
        '<link rel="stylesheet" href="/styles.css" />',
        f"<style>\n{styles_css}\n</style>",
    ).replace(
        '<script src="/app.js"></script>',
        f"{inline_script}\n<script>\n{app_js}\n</script>",
    )
    return html


class WrappedHandler(BaseHTTPRequestHandler):
    """Manejador HTTP para el frontend y los endpoints JSON del Book Wrapped."""

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, status: int, content_type: str, data: bytes, extra_headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if path == "/api/wrapped":
            try:
                library = _get_or_sync_library()
                years = available_years(library)
                raw_year = (query.get("year") or [None])[0]
                target_year = int(raw_year) if raw_year else years[0]
                data = compute_wrapped(library, target_year)
                self._send_json(HTTPStatus.OK, data)
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
            return

        if path == "/api/export":
            try:
                library = _get_or_sync_library()
                years = available_years(library)
                raw_year = (query.get("year") or [None])[0]
                target_year = int(raw_year) if raw_year else years[0]
                data = compute_wrapped(library, target_year)
                html = build_standalone_html(data)
                OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
                filename = f"book_wrapped_{target_year}.html"
                (OUTPUT_DIR / filename).write_text(html, encoding="utf-8")
                self._send_bytes(
                    HTTPStatus.OK,
                    "text/html; charset=utf-8",
                    html.encode("utf-8"),
                    {"Content-Disposition": f'attachment; filename="{filename}"'},
                )
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
            return

        # Archivos estáticos
        rel_path = "index.html" if path in {"/", ""} else path.lstrip("/")
        target_file = (WEB_DIR / rel_path).resolve()
        if not str(target_file).startswith(str(WEB_DIR.resolve())) or not target_file.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Archivo no encontrado"})
            return

        mime, _ = mimetypes.guess_type(str(target_file))
        content_type = f"{mime or 'application/octet-stream'}; charset=utf-8" if (mime or "").startswith("text/") or mime == "application/javascript" else (mime or "application/octet-stream")
        self._send_bytes(HTTPStatus.OK, content_type, target_file.read_bytes())

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/sync":
            query = urllib.parse.parse_qs(parsed.query)
            try:
                with _SYNC_LOCK:
                    library = sync_from_notion()
                years = available_years(library)
                raw_year = (query.get("year") or [None])[0]
                target_year = int(raw_year) if raw_year else years[0]
                data = compute_wrapped(library, target_year)
                self._send_json(HTTPStatus.OK, data)
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint no encontrado"})


def run_server(host: str = "127.0.0.1", port: int = 8765, open_browser: bool = True) -> None:
    """Arranca el servidor HTTP local del Book Wrapped."""
    server = ThreadingHTTPServer((host, port), WrappedHandler)
    url = f"http://{host}:{port}"
    print(f"Book Wrapped activo en {url}")
    print("Pulsa Ctrl+C para detener el servidor.")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Servidor local de Book Wrapped.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    run_server(host=args.host, port=args.port, open_browser=not args.no_browser)
