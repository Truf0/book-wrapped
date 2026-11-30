"""Tests unitarios para el cálculo de métricas del Book Wrapped y exportación HTML."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from analytics import available_years, compute_wrapped
from server import build_standalone_html


def _sample_library() -> dict:
    return {
        "synced_at": "2026-11-30T20:00:00+00:00",
        "authors": {
            "a1": {"id": "a1", "name": "Autora Nueva", "avatar_url": None, "book_ids": [], "series_ids": []},
            "a2": {"id": "a2", "name": "Autor Histórico", "avatar_url": None, "book_ids": [], "series_ids": []},
            "a3": {"id": "a3", "name": "Autor 2025", "avatar_url": None, "book_ids": [], "series_ids": []},
        },
        "genres": {
            "g1": {"id": "g1", "name": "Novela negra", "book_ids": [], "series_ids": []},
            "g2": {"id": "g2", "name": "Fantasía", "book_ids": [], "series_ids": []},
        },
        "series": {
            "s1": {
                "id": "s1",
                "name": "Trilogía Oscura",
                "status": "Leído",
                "banner_url": None,
                "book_ids": ["b1", "b2", "b3"],
                "author_ids": ["a2"],
                "genre_ids": ["g1"],
            },
            "s2": {
                "id": "s2",
                "name": "Duología Nueva",
                "status": "Leyendo",
                "banner_url": None,
                "book_ids": ["b4", "b5"],
                "author_ids": ["a1"],
                "genre_ids": ["g2"],
            },
        },
        "books": [
            # Libro 1 de Trilogía Oscura leído antes de 2025 (sin fecha)
            {
                "id": "b1",
                "title": "Oscura I",
                "status": "Leído",
                "read_date": None,
                "reread_dates": [],
                "rating": 4,
                "rating_raw": "🌻🌻🌻🌻",
                "favorite": False,
                "english": False,
                "total_pages": 300,
                "saga_number": 1,
                "publisher": "Planeta",
                "tones": ["Oscuro"],
                "paces": ["Fluido"],
                "narrators": ["Primera Persona"],
                "colors": ["Negro"],
                "published_date": "2020-01-01",
                "cover_url": None,
                "author_ids": ["a2"],
                "genre_ids": ["g1"],
                "series_ids": ["s1"],
            },
            # Libro 2 de Trilogía Oscura leído en 2025
            {
                "id": "b2",
                "title": "Oscura II",
                "status": "Leído",
                "read_date": "2025-05-10",
                "reread_dates": [],
                "rating": 5,
                "rating_raw": "🌻🌻🌻🌻🌻",
                "favorite": True,
                "english": False,
                "total_pages": 350,
                "saga_number": 2,
                "publisher": "Planeta",
                "tones": ["Tenso"],
                "paces": ["Adictivo"],
                "narrators": ["Primera Persona"],
                "colors": ["Rojo"],
                "published_date": "2021-01-01",
                "cover_url": None,
                "author_ids": ["a2"],
                "genre_ids": ["g1"],
                "series_ids": ["s1"],
            },
            # Libro 3 de Trilogía Oscura leído en 2026 (termina la saga)
            {
                "id": "b3",
                "title": "Oscura III",
                "status": "Leído",
                "read_date": "2026-03-15",
                "reread_dates": [],
                "rating": 5,
                "rating_raw": "🌻🌻🌻🌻🌻",
                "favorite": True,
                "english": False,
                "total_pages": 400,
                "saga_number": 3,
                "publisher": "Planeta",
                "tones": ["Oscuro", "Tenso"],
                "paces": ["Adictivo"],
                "narrators": ["Primera Persona"],
                "colors": ["Negro"],
                "published_date": "2022-01-01",
                "cover_url": None,
                "author_ids": ["a2"],
                "genre_ids": ["g1"],
                "series_ids": ["s1"],
            },
            # Libro 1 de Duología Nueva leído en 2026 (empieza saga nueva + autora nueva)
            {
                "id": "b4",
                "title": "Nueva I",
                "status": "Leído",
                "read_date": "2026-03-22",
                "reread_dates": [],
                "rating": 4,
                "rating_raw": "🌻🌻🌻🌻",
                "favorite": False,
                "english": True,
                "total_pages": 250,
                "saga_number": 1,
                "publisher": "Orbit",
                "tones": ["Épico"],
                "paces": ["Rápido"],
                "narrators": ["Tercera Persona"],
                "colors": ["Azul"],
                "published_date": "2024-06-01",
                "cover_url": None,
                "author_ids": ["a1"],
                "genre_ids": ["g2"],
                "series_ids": ["s2"],
            },
            # Libro 2 de Duología Nueva aún por leer
            {
                "id": "b5",
                "title": "Nueva II",
                "status": "Por leer",
                "read_date": None,
                "reread_dates": [],
                "rating": None,
                "rating_raw": "",
                "favorite": False,
                "english": True,
                "total_pages": 280,
                "saga_number": 2,
                "publisher": "Orbit",
                "tones": [],
                "paces": [],
                "narrators": [],
                "colors": [],
                "published_date": None,
                "cover_url": None,
                "author_ids": ["a1"],
                "genre_ids": ["g2"],
                "series_ids": ["s2"],
            },
            # Segundo libro de Autora Nueva en 2026 (multi en año) + Novela negra
            {
                "id": "b6",
                "title": "Standalone Negra",
                "status": "Leído",
                "read_date": "2026-08-01",
                "reread_dates": [],
                "rating": 4,
                "rating_raw": "🌻🌻🌻🌻",
                "favorite": False,
                "english": False,
                "total_pages": 320,
                "saga_number": None,
                "publisher": "Alfaguara",
                "tones": ["Tenso"],
                "paces": ["Fluido"],
                "narrators": ["Primera Persona"],
                "colors": ["Negro"],
                "published_date": "2019-03-10",
                "cover_url": None,
                "author_ids": ["a1"],
                "genre_ids": ["g1"],
                "series_ids": [],
            },
            # Libro leído en 2025 y releído en 2026 mediante reread_dates
            {
                "id": "b7",
                "title": "Relectura 2026",
                "status": "Leído",
                "read_date": "2025-11-02",
                "reread_dates": ["2026-10-10"],
                "rating": 5,
                "rating_raw": "🌻🌻🌻🌻🌻",
                "favorite": False,
                "english": False,
                "total_pages": 200,
                "saga_number": None,
                "publisher": "Austral",
                "tones": ["Acogedor"],
                "paces": ["Fluido"],
                "narrators": ["Coral"],
                "colors": ["Dorado"],
                "published_date": "1995-01-01",
                "cover_url": None,
                "author_ids": ["a3"],
                "genre_ids": ["g1"],
                "series_ids": [],
            },
        ],
    }


class TestWrappedAnalytics(unittest.TestCase):
    def test_available_years(self) -> None:
        self.assertEqual(available_years(_sample_library()), [2026, 2025])

    def test_2026_summary_genres_authors_and_series(self) -> None:
        w = compute_wrapped(_sample_library(), 2026)

        # 3 libros primarios (b3, b4, b6) + 1 relectura (b7) = 4 lecturas en 2026
        self.assertEqual(w["summary"]["total_unique_books"], 4)
        self.assertEqual(w["summary"]["reread_count"], 1)
        self.assertEqual(w["summary"]["total_pages"], 400 + 250 + 320 + 200)
        self.assertEqual(w["best_month"]["name"], "Marzo")
        self.assertEqual(w["best_month"]["books"], 2)

        # Géneros: Novela negra (b3, b6, b7 = 3), Fantasía (b4 = 1)
        self.assertEqual(w["genres"]["top_genre"]["name"], "Novela negra")
        self.assertEqual(w["genres"]["top_genre"]["count"], 3)

        # Autores en 2026: a1 (nueva, 2 libros en 2026), a2 (repetido pre-2026), a3 (repetido 2025)
        self.assertEqual(w["authors"]["total_distinct"], 3)
        self.assertEqual(w["authors"]["new_count"], 1)
        self.assertEqual(w["authors"]["returning_count"], 2)
        self.assertEqual(w["authors"]["multi_in_year_count"], 1)
        self.assertEqual(w["authors"]["new"][0]["name"], "Autora Nueva")

        # Sagas en 2026: s1 terminada (3 de 3, no empezada en 2026), s2 empezada (1 de 2, no terminada)
        self.assertEqual(w["series"]["total_touched"], 2)
        self.assertEqual(w["series"]["started_count"], 1)
        self.assertEqual(w["series"]["finished_count"], 1)
        self.assertEqual(w["series"]["ongoing_count"], 1)

        by_name = {s["name"]: s for s in w["series"]["all"]}
        self.assertEqual(by_name["Trilogía Oscura"]["lifecycle"], "Terminada")
        self.assertEqual(by_name["Trilogía Oscura"]["read_up_to_year_count"], 3)
        self.assertEqual(by_name["Duología Nueva"]["lifecycle"], "Empezada")
        self.assertEqual(by_name["Duología Nueva"]["read_up_to_year_count"], 1)

    def test_2025_series_progress_excludes_2026_books(self) -> None:
        w2025 = compute_wrapped(_sample_library(), 2025)
        by_name = {s["name"]: s for s in w2025["series"]["all"]}
        self.assertEqual(by_name["Trilogía Oscura"]["read_up_to_year_count"], 2)
        self.assertFalse(by_name["Trilogía Oscura"]["finished_in_year"])
        self.assertEqual(by_name["Trilogía Oscura"]["lifecycle"], "En curso")

    def test_standalone_html_contains_embedded_payload(self) -> None:
        w = compute_wrapped(_sample_library(), 2026)
        html = build_standalone_html(w)
        self.assertIn("window.__EMBEDDED_WRAPPED__", html)
        self.assertIn("Novela negra", html)
        self.assertNotIn('<script src="/app.js"></script>', html)

    def test_all_covers_and_vercel_handlers(self) -> None:
        app_js = (ROOT / "public" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn(".slice(0, 14)", app_js)
        self.assertIn("cover-wall", app_js)

        import importlib.util

        for name in ["wrapped", "sync", "export"]:
            spec = importlib.util.spec_from_file_location(f"api_{name}", ROOT / "api" / f"{name}.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            self.assertTrue(hasattr(mod, "handler"))


if __name__ == "__main__":
    unittest.main()
