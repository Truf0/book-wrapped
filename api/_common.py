"""Utilidades compartidas para las funciones serverless de Vercel (/api/*)."""

from __future__ import annotations

import json
import sys
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from analytics import available_years, compute_wrapped
from notion_sync import load_cached_library, sync_from_notion


def get_library(force_sync: bool = False) -> dict[str, Any]:
    """Obtiene la biblioteca desde caché reciente (/tmp) o sincroniza desde Notion."""
    if not force_sync:
        cached = load_cached_library(max_age_seconds=300)
        if cached is not None:
            return cached
    return sync_from_notion()


def parse_target_year(path: str, library: dict[str, Any]) -> int:
    """Resuelve el parámetro ?year=... o devuelve el año más reciente disponible."""
    parsed = urllib.parse.urlparse(path)
    query = urllib.parse.parse_qs(parsed.query)
    raw_year = (query.get("year") or [None])[0]
    years = available_years(library)
    return int(raw_year) if raw_year else years[0]


def send_json(handler: BaseHTTPRequestHandler, status: int, payload: dict[str, Any]) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


def handle_wrapped_request(handler: BaseHTTPRequestHandler, force_sync: bool = False) -> None:
    try:
        library = get_library(force_sync=force_sync)
        target_year = parse_target_year(handler.path, library)
        data = compute_wrapped(library, target_year)
        send_json(handler, HTTPStatus.OK, data)
    except Exception as exc:
        send_json(handler, HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
