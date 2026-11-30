"""Inspecciona el esquema de tu base de datos de Notion y lo guarda en schema.json."""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"
PROJECT_DIR = Path(__file__).resolve().parent


def load_dotenv(env_path: Path) -> None:
    """Carga variables KEY=VALUE desde un archivo .env sin dependencias externas."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def extract_notion_id(raw_value: str) -> str:
    """Extrae un UUID de 32 caracteres hexadecimales desde una URL o ID de Notion."""
    cleaned = raw_value.strip().split("?", 1)[0].split("#", 1)[0]
    uuid_match = re.search(
        r"([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})",
        cleaned,
    )
    if uuid_match:
        return uuid_match.group(1).lower()

    hex_match = re.search(r"([0-9a-fA-F]{32})(?:/)?$", cleaned)
    if hex_match:
        h = hex_match.group(1).lower()
        return f"{h[0:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"

    raise ValueError(
        "No se pudo reconocer un ID válido de base de datos en NOTION_DATABASE_ID. "
        "Pega la URL de la base de datos o su ID de 32 caracteres."
    )


def notion_get(path: str, token: str) -> dict[str, Any]:
    """Ejecuta una petición GET autenticada a la API de Notion."""
    req = urllib.request.Request(
        url=f"{NOTION_API_BASE}{path}",
        method="GET",
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": NOTION_VERSION,
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def summarize_property(prop: dict[str, Any]) -> dict[str, Any]:
    """Extrae metadatos relevantes de una propiedad sin incluir datos personales."""
    prop_type = prop.get("type", "unknown")
    summary: dict[str, Any] = {
        "id": prop.get("id"),
        "type": prop_type,
    }
    type_config = prop.get(prop_type)
    if isinstance(type_config, dict):
        if prop_type in {"select", "multi_select", "status"}:
            summary["options"] = [
                opt.get("name") for opt in type_config.get("options", []) if opt.get("name")
            ]
        elif prop_type == "relation":
            summary["relation_database_id"] = type_config.get("database_id")
            summary["relation_type"] = type_config.get("type")
        elif prop_type == "rollup":
            summary["rollup"] = {
                "relation_property_name": type_config.get("relation_property_name"),
                "rollup_property_name": type_config.get("rollup_property_name"),
                "function": type_config.get("function"),
            }
        elif prop_type == "formula":
            summary["formula_expression"] = type_config.get("expression")
        elif prop_type == "number":
            summary["format"] = type_config.get("format")
    return summary


def extract_title(db_obj: dict[str, Any]) -> str:
    """Devuelve el título legible de una base de datos de Notion."""
    parts = db_obj.get("title", [])
    title = "".join(part.get("plain_text", "") for part in parts).strip()
    return title or "(Sin título)"


def main() -> int:
    load_dotenv(PROJECT_DIR / ".env")
    token = os.environ.get("NOTION_TOKEN", "").strip()
    raw_db_id = os.environ.get("NOTION_DATABASE_ID", "").strip()

    if not token:
        print("Error: falta NOTION_TOKEN en el archivo .env", file=sys.stderr)
        return 1
    if not raw_db_id:
        print("Error: falta NOTION_DATABASE_ID en el archivo .env", file=sys.stderr)
        return 1

    try:
        root_db_id = extract_notion_id(raw_db_id)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    queue = [root_db_id]
    visited: set[str] = set()
    databases: dict[str, Any] = {}
    warnings: list[str] = []

    while queue:
        db_id = queue.pop(0)
        if db_id in visited:
            continue
        visited.add(db_id)

        try:
            db_obj = notion_get(f"/databases/{db_id}", token)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if db_id == root_db_id:
                print(
                    f"Error HTTP {exc.code} al leer la base de datos {db_id}.\n"
                    "Comprueba que:\n"
                    "  1) El NOTION_TOKEN es correcto.\n"
                    "  2) Has conectado la integración a tu base de datos ('...' -> Connections).\n"
                    f"Detalle: {body}",
                    file=sys.stderr,
                )
                return 1
            warnings.append(
                f"No se pudo acceder a la base de datos relacionada {db_id} (HTTP {exc.code}). "
                "Añade la integración en '...' -> Connections en esa base de datos también."
            )
            continue
        except urllib.error.URLError as exc:
            print(f"Error de conexión con la API de Notion: {exc}", file=sys.stderr)
            return 1

        props_raw = db_obj.get("properties", {})
        props_summary = {
            name: summarize_property(cfg) for name, cfg in props_raw.items()
        }

        for cfg in props_summary.values():
            rel_id = cfg.get("relation_database_id")
            if rel_id and rel_id not in visited:
                queue.append(rel_id)

        databases[db_id] = {
            "title": extract_title(db_obj),
            "is_root": db_id == root_db_id,
            "properties": props_summary,
        }

    output = {
        "root_database_id": root_db_id,
        "databases": databases,
        "warnings": warnings,
    }

    out_path = PROJECT_DIR / "schema.json"
    out_path.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Esquema guardado correctamente en: {out_path}")
    for db_id, info in databases.items():
        tag = " [PRINCIPAL]" if info["is_root"] else " [RELACIONADA]"
        print(f"- {info['title']}{tag} ({len(info['properties'])} propiedades)")
        for prop_name, prop_info in info["properties"].items():
            print(f"    • {prop_name} ({prop_info['type']})")

    if warnings:
        print("\nAvisos:")
        for w in warnings:
            print(f"  ! {w}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
