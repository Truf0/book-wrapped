"""Endpoint serverless GET /api/export."""

from __future__ import annotations

import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import get_library, parse_target_year, send_json
from analytics import compute_wrapped
from server import build_standalone_html


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        try:
            library = get_library(force_sync=False)
            target_year = parse_target_year(self.path, library)
            data = compute_wrapped(library, target_year)
            html = build_standalone_html(data).encode("utf-8")
            filename = f"book_wrapped_{target_year}.html"

            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(html)
        except Exception as exc:
            send_json(self, HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
