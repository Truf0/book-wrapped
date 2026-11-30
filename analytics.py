"""Motor de análisis y métricas estilo Spotify Wrapped para tu biblioteca de Notion."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from typing import Any

MONTH_NAMES_ES = [
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
]


def _parse_year(date_str: str | None) -> int | None:
    if not date_str or len(date_str) < 4:
        return None
    try:
        return int(date_str[:4])
    except ValueError:
        return None


def _parse_month(date_str: str | None) -> int | None:
    if not date_str or len(date_str) < 7:
        return None
    try:
        month = int(date_str[5:7])
        return month if 1 <= month <= 12 else None
    except ValueError:
        return None


def available_years(library: dict[str, Any]) -> list[int]:
    """Devuelve los años disponibles ordenados de más reciente a más antiguo."""
    years: set[int] = set()
    for book in library.get("books", []):
        if book.get("status") == "Leído":
            y = _parse_year(book.get("read_date"))
            if y:
                years.add(y)
        for rd in book.get("reread_dates", []):
            y = _parse_year(rd)
            if y:
                years.add(y)
    if not years:
        years.add(datetime.now().year)
    return sorted(years, reverse=True)


def _book_read_years(book: dict[str, Any]) -> list[tuple[int | None, str | None, bool]]:
    """Lista de eventos de lectura (año, fecha_str, es_relectura) de un libro."""
    events: list[tuple[int | None, str | None, bool]] = []
    primary_date = book.get("read_date")
    if book.get("status") == "Leído":
        events.append((_parse_year(primary_date), primary_date, False))

    seen_reread: set[str] = set()
    for rd in book.get("reread_dates", []):
        if rd and rd != primary_date and rd not in seen_reread:
            seen_reread.add(rd)
            events.append((_parse_year(rd), rd, True))
    return events


def _was_read_before_year(book: dict[str, Any], year: int) -> bool:
    """True si el libro se leyó en un año anterior a `year` (incluye 'Leído' sin fecha)."""
    if book.get("status") != "Leído":
        return False
    primary_year = _parse_year(book.get("read_date"))
    if primary_year is None:
        # Libros marcados como Leído antes de empezar a registrar fechas (pre-2025)
        return True
    if primary_year < year:
        return True
    for rd in book.get("reread_dates", []):
        ry = _parse_year(rd)
        if ry is not None and ry < year:
            return True
    return False


def _was_read_up_to_year(book: dict[str, Any], year: int) -> bool:
    """True si el libro ya estaba leído en `year` o antes."""
    if book.get("status") != "Leído":
        return False
    primary_year = _parse_year(book.get("read_date"))
    if primary_year is None or primary_year <= year:
        return True
    return any((_parse_year(rd) or 9999) <= year for rd in book.get("reread_dates", []))


def _was_read_after_year(book: dict[str, Any], year: int) -> bool:
    if book.get("status") != "Leído":
        return False
    primary_year = _parse_year(book.get("read_date"))
    return primary_year is not None and primary_year > year


def compute_wrapped(library: dict[str, Any], year: int) -> dict[str, Any]:
    """Calcula todas las métricas del Book Wrapped para un año dado."""
    books: list[dict[str, Any]] = library.get("books", [])
    authors_map: dict[str, dict[str, Any]] = library.get("authors", {})
    genres_map: dict[str, dict[str, Any]] = library.get("genres", {})
    series_map: dict[str, dict[str, Any]] = library.get("series", {})
    books_by_id: dict[str, dict[str, Any]] = {b["id"]: b for b in books}

    # Eventos de lectura dentro del año objetivo
    year_events: list[dict[str, Any]] = []
    for book in books:
        for ev_year, ev_date, is_reread in _book_read_years(book):
            if ev_year == year:
                year_events.append({
                    "book": book,
                    "date": ev_date,
                    "month": _parse_month(ev_date),
                    "is_reread": is_reread,
                })

    year_events.sort(key=lambda e: (e["date"] or "", e["book"].get("title", "")))

    # Libros únicos leídos en el año (por si un libro tuviera 2 lecturas en el mismo año)
    unique_year_books: list[dict[str, Any]] = []
    seen_book_ids: set[str] = set()
    for ev in year_events:
        b = ev["book"]
        if b["id"] not in seen_book_ids:
            seen_book_ids.add(b["id"])
            unique_year_books.append(b)

    total_readings = len(year_events)
    total_unique_books = len(unique_year_books)
    reread_count = sum(1 for ev in year_events if ev["is_reread"])

    # Páginas y valoraciones
    pages_list = [
        int(ev["book"]["total_pages"])
        for ev in year_events
        if ev["book"].get("total_pages") and ev["book"]["total_pages"] > 0
    ]
    total_pages = sum(pages_list)
    avg_pages = round(total_pages / len(pages_list)) if pages_list else 0

    ratings = [b["rating"] for b in unique_year_books if b.get("rating")]
    avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else None
    rating_dist = {
        str(stars): sum(1 for b in unique_year_books if b.get("rating") == stars)
        for stars in range(5, 0, -1)
    }

    english_count = sum(1 for b in unique_year_books if b.get("english"))
    favorites = [b for b in unique_year_books if b.get("favorite")]
    five_stars = [b for b in unique_year_books if b.get("rating") == 5]

    # Ritmo mensual
    monthly = [
        {"month": idx + 1, "name": MONTH_NAMES_ES[idx], "books": 0, "pages": 0, "titles": []}
        for idx in range(12)
    ]
    for ev in year_events:
        m = ev["month"]
        if m:
            slot = monthly[m - 1]
            slot["books"] += 1
            slot["pages"] += int(ev["book"].get("total_pages") or 0)
            slot["titles"].append(ev["book"]["title"])

    best_month = max(monthly, key=lambda x: (x["books"], x["pages"]), default=None)
    if best_month and best_month["books"] == 0:
        best_month = None

    # Géneros
    genre_books: dict[str, list[dict[str, Any]]] = defaultdict(list)
    untagged_genre_count = 0
    for b in unique_year_books:
        gids = b.get("genre_ids") or []
        if not gids:
            untagged_genre_count += 1
            continue
        for gid in gids:
            gname = (genres_map.get(gid) or {}).get("name", "Género desconocido")
            genre_books[gname].append(b)

    genres_breakdown = [
        {
            "name": name,
            "count": len(blist),
            "percentage": round((len(blist) / total_unique_books) * 100, 1) if total_unique_books else 0.0,
            "pages": sum(int(b.get("total_pages") or 0) for b in blist),
            "books": [b["title"] for b in blist],
        }
        for name, blist in genre_books.items()
    ]
    genres_breakdown.sort(key=lambda x: (-x["count"], -x["pages"], x["name"]))

    # Autores: nuevos vs repetidos de años anteriores vs múltiples libros en el mismo año
    author_year_books: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for b in unique_year_books:
        for aid in b.get("author_ids") or []:
            author_year_books[aid].append(b)

    # Precomputar todos los libros leídos antes del año por autor
    author_prev_books: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for b in books:
        if _was_read_before_year(b, year):
            for aid in b.get("author_ids") or []:
                author_prev_books[aid].append(b)

    authors_list: list[dict[str, Any]] = []
    for aid, ybooks in author_year_books.items():
        ainfo = authors_map.get(aid) or {}
        prev_books = author_prev_books.get(aid, [])
        is_new = len(prev_books) == 0
        authors_list.append({
            "id": aid,
            "name": ainfo.get("name", "Autor desconocido"),
            "avatar_url": ainfo.get("avatar_url"),
            "books_in_year": len(ybooks),
            "pages_in_year": sum(int(b.get("total_pages") or 0) for b in ybooks),
            "titles_in_year": [b["title"] for b in ybooks],
            "previous_books_count": len(prev_books),
            "is_new": is_new,
            "is_returning": not is_new,
            "is_multi_in_year": len(ybooks) >= 2,
        })

    authors_list.sort(key=lambda x: (-x["books_in_year"], -x["pages_in_year"], x["name"]))
    new_authors = [a for a in authors_list if a["is_new"]]
    returning_authors = [a for a in authors_list if a["is_returning"]]
    multi_year_authors = [a for a in authors_list if a["is_multi_in_year"]]

    # Sagas / Series
    series_year_books: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for b in unique_year_books:
        for sid in b.get("series_ids") or []:
            series_year_books[sid].append(b)

    # Mapa completo de libros por serie (combinando ambos lados de la relación)
    all_books_per_series: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for sid, sinfo in series_map.items():
        for bid in sinfo.get("book_ids") or []:
            if bid in books_by_id:
                all_books_per_series[sid][bid] = books_by_id[bid]
    for b in books:
        for sid in b.get("series_ids") or []:
            all_books_per_series[sid][b["id"]] = b

    series_list: list[dict[str, Any]] = []
    for sid, ybooks in series_year_books.items():
        sinfo = series_map.get(sid) or {}
        series_books = list(all_books_per_series.get(sid, {}).values())
        series_books.sort(key=lambda b: (b.get("saga_number") is None, b.get("saga_number") or 9999, b["title"]))

        total_in_series = len(series_books)
        read_before = [b for b in series_books if _was_read_before_year(b, year)]
        read_up_to = [b for b in series_books if _was_read_up_to_year(b, year)]
        read_after = [b for b in series_books if _was_read_after_year(b, year)]

        started_in_year = len(read_before) == 0 and len(ybooks) > 0
        all_read_by_year = total_in_series > 0 and len(read_up_to) == total_in_series
        marked_finished = sinfo.get("status") == "Leído" and len(read_after) == 0
        finished_in_year = len(ybooks) > 0 and (all_read_by_year or marked_finished)

        if started_in_year and finished_in_year:
            lifecycle = "Empezada y terminada"
        elif started_in_year:
            lifecycle = "Empezada"
        elif finished_in_year:
            lifecycle = "Terminada"
        else:
            lifecycle = "En curso"

        numbers_read_in_year = sorted(
            [int(b["saga_number"]) for b in ybooks if b.get("saga_number") is not None]
        )

        series_list.append({
            "id": sid,
            "name": sinfo.get("name", "Serie sin nombre"),
            "banner_url": sinfo.get("banner_url"),
            "notion_status": sinfo.get("status"),
            "total_books": total_in_series,
            "read_in_year_count": len(ybooks),
            "read_up_to_year_count": len(read_up_to),
            "numbers_read_in_year": numbers_read_in_year,
            "titles_read_in_year": [b["title"] for b in ybooks],
            "started_in_year": started_in_year,
            "finished_in_year": finished_in_year,
            "lifecycle": lifecycle,
            "progress_pct": round((len(read_up_to) / total_in_series) * 100) if total_in_series else 0,
        })

    series_list.sort(key=lambda x: (-x["read_in_year_count"], -x["progress_pct"], x["name"]))

    # ADN Lector: Tono, Ritmo, Narrador, Editorial, Color
    def _top_counts(field: str, is_list: bool = True, limit: int = 8) -> list[dict[str, Any]]:
        counter: Counter[str] = Counter()
        for b in unique_year_books:
            val = b.get(field)
            if is_list:
                for item in val or []:
                    counter[item] += 1
            elif val:
                counter[val] += 1
        return [{"name": k, "count": v} for k, v in counter.most_common(limit)]

    # Récords extremos
    books_with_pages = [b for b in unique_year_books if b.get("total_pages") and b["total_pages"] > 0]
    longest_book = max(books_with_pages, key=lambda b: b["total_pages"], default=None)
    shortest_book = min(books_with_pages, key=lambda b: b["total_pages"], default=None)

    books_with_pub = [b for b in unique_year_books if b.get("published_date")]
    oldest_pub = min(books_with_pub, key=lambda b: b["published_date"], default=None)
    newest_pub = max(books_with_pub, key=lambda b: b["published_date"], default=None)

    # Comparativa año anterior
    prev_year_books = [
        b for b in books
        if b.get("status") == "Leído" and _parse_year(b.get("read_date")) == year - 1
    ]

    def _serialize_book_card(b: dict[str, Any] | None) -> dict[str, Any] | None:
        if not b:
            return None
        return {
            "id": b["id"],
            "title": b["title"],
            "authors": [
                (authors_map.get(aid) or {}).get("name", "Desconocido")
                for aid in (b.get("author_ids") or [])
            ] or ([b["author_text_fallback"]] if b.get("author_text_fallback") else []),
            "genres": [
                (genres_map.get(gid) or {}).get("name", "")
                for gid in (b.get("genre_ids") or [])
            ],
            "series": [
                (series_map.get(sid) or {}).get("name", "")
                for sid in (b.get("series_ids") or [])
            ],
            "saga_number": int(b["saga_number"]) if b.get("saga_number") is not None else None,
            "read_date": b.get("read_date"),
            "pages": int(b["total_pages"]) if b.get("total_pages") else None,
            "rating": b.get("rating"),
            "rating_raw": b.get("rating_raw"),
            "favorite": b.get("favorite", False),
            "english": b.get("english", False),
            "publisher": b.get("publisher"),
            "tones": b.get("tones", []),
            "paces": b.get("paces", []),
            "narrators": b.get("narrators", []),
            "colors": b.get("colors", []),
            "cover_url": b.get("cover_url"),
            "published_date": b.get("published_date"),
            "url": b.get("url"),
        }

    # Hall of Fame: favoritos + 5 girasoles sin duplicar
    hall_map: dict[str, dict[str, Any]] = {}
    for b in favorites + five_stars:
        hall_map[b["id"]] = b
    hall_of_fame = [_serialize_book_card(b) for b in hall_map.values()]

    return {
        "year": year,
        "available_years": available_years(library),
        "synced_at": library.get("synced_at"),
        "summary": {
            "total_readings": total_readings,
            "total_unique_books": total_unique_books,
            "reread_count": reread_count,
            "total_pages": total_pages,
            "avg_pages": avg_pages,
            "avg_rating": avg_rating,
            "rating_distribution": rating_dist,
            "english_books": english_count,
            "spanish_books": total_unique_books - english_count,
            "favorites_count": len(favorites),
            "five_stars_count": len(five_stars),
            "prev_year_books": len(prev_year_books),
            "delta_prev_year": total_unique_books - len(prev_year_books) if prev_year_books else None,
        },
        "monthly": monthly,
        "best_month": best_month,
        "genres": {
            "total_distinct": len(genres_breakdown),
            "top_genre": genres_breakdown[0] if genres_breakdown else None,
            "untagged_books": untagged_genre_count,
            "breakdown": genres_breakdown,
        },
        "authors": {
            "total_distinct": len(authors_list),
            "new_count": len(new_authors),
            "returning_count": len(returning_authors),
            "multi_in_year_count": len(multi_year_authors),
            "top_author": authors_list[0] if authors_list else None,
            "all": authors_list,
            "new": new_authors,
            "returning": returning_authors,
            "multi_in_year": multi_year_authors,
        },
        "series": {
            "total_touched": len(series_list),
            "started_count": sum(1 for s in series_list if s["started_in_year"]),
            "finished_count": sum(1 for s in series_list if s["finished_in_year"]),
            "started_and_finished_count": sum(
                1 for s in series_list if s["started_in_year"] and s["finished_in_year"]
            ),
            "ongoing_count": sum(1 for s in series_list if not s["finished_in_year"]),
            "all": series_list,
        },
        "dna": {
            "tones": _top_counts("tones", is_list=True),
            "paces": _top_counts("paces", is_list=True),
            "narrators": _top_counts("narrators", is_list=True),
            "publishers": _top_counts("publisher", is_list=False),
            "colors": _top_counts("colors", is_list=True, limit=12),
        },
        "records": {
            "longest": _serialize_book_card(longest_book),
            "shortest": _serialize_book_card(shortest_book),
            "oldest_published": _serialize_book_card(oldest_pub),
            "newest_published": _serialize_book_card(newest_pub),
        },
        "hall_of_fame": hall_of_fame,
        "books": [_serialize_book_card(ev["book"]) for ev in year_events],
    }
