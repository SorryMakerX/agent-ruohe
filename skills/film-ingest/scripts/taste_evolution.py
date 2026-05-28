#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
from datetime import datetime
from pathlib import Path

try:
    from . import utils
    from . import taste_decisions
except ImportError:
    import utils  # type: ignore
    import taste_decisions  # type: ignore

MIN_RATE = 7.0
MAX_CANDIDATES = 12
MAX_ADDITIONS = 2
STRIP_TITLE_CHARS = "《》「」『』“”‘’"


def get_db() -> sqlite3.Connection:
    conn = utils.get_db()
    conn.row_factory = sqlite3.Row
    return conn


def normalize_title(title: str) -> str:
    stripped = str(title or "").strip().strip(STRIP_TITLE_CHARS)
    return " ".join(stripped.split()).lower()


def comparison_title_key(title: str) -> str:
    normalized = normalize_title(title)
    return "".join(ch for ch in normalized.casefold() if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")


def title_in_db(conn: sqlite3.Connection, title: str) -> bool:
    return conn.execute("SELECT 1 FROM films WHERE title = ? LIMIT 1", (title,)).fetchone() is not None


def douban_id_in_db(conn: sqlite3.Connection, douban_id: str) -> bool:
    return conn.execute("SELECT 1 FROM films WHERE douban_id = ? LIMIT 1", (douban_id,)).fetchone() is not None


def fetch_hot() -> list[dict]:
    try:
        result = subprocess.run(["douban", "hot", "--json"], capture_output=True, text=True, timeout=30, check=False)
        if result.returncode != 0:
            return []
        return json.loads(result.stdout)
    except Exception:
        return []


def fetch_movie_detail(douban_id: str) -> dict | None:
    try:
        result = subprocess.run(["douban", "movie", douban_id, "--json"], capture_output=True, text=True, timeout=30, check=False)
        if result.returncode != 0:
            return None
        return json.loads(result.stdout)
    except Exception:
        return None


def _as_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [part.strip() for part in value.replace("，", ",").split(",") if part.strip()]
    return [str(value).strip()]


def _director_names(value: object) -> list[str]:
    if not value:
        return []
    if isinstance(value, list):
        names = []
        for item in value:
            if isinstance(item, str) and item.strip():
                names.append(item.strip())
            elif isinstance(item, dict):
                name = str(item.get("name", "")).strip()
                if name:
                    names.append(name)
        return names
    return [str(value).strip()]


def collect(max_candidates: int = MAX_CANDIDATES) -> dict:
    payload = {
        "schema": "film_taste_prepare.v1",
        "generated_at": datetime.now().isoformat(),
        "max_additions": MAX_ADDITIONS,
        "stats": {
            "hot_total": 0,
            "rate_passed": 0,
            "detail_fetched": 0,
            "candidates_returned": 0,
        },
        "current_taste": [],
        "candidates": [],
    }
    hot_list = fetch_hot()
    payload["stats"]["hot_total"] = len(hot_list)
    if not hot_list:
        return payload
    conn = get_db()
    try:
        current = conn.execute(
            """
            SELECT f.id, f.title, f.original_title, f.genres, f.director, f.douban_score,
                   t.status, t.current_episode, t.total_episodes, t.source
            FROM tracking t
            JOIN films f ON f.id = t.film_id
            WHERE t.collection = 'taste' AND t.owner = 'ruohe'
            ORDER BY f.id
            """
        ).fetchall()
        payload["current_taste"] = [dict(row) for row in current]
        for hot_index, item in enumerate(hot_list, start=1):
            if len(payload["candidates"]) >= max_candidates:
                break
            try:
                rate = float(item.get("rate", 0))
            except (TypeError, ValueError):
                rate = 0
            if rate < MIN_RATE:
                continue
            payload["stats"]["rate_passed"] += 1
            douban_id = str(item.get("id") or "")
            if not douban_id:
                continue
            detail = fetch_movie_detail(douban_id)
            if not detail:
                continue
            payload["stats"]["detail_fetched"] += 1
            title = str(detail.get("title") or item.get("title") or "").strip()
            candidate = {
                "douban_id": douban_id,
                "title": title,
                "original_title": str(detail.get("original_title") or "").strip(),
                "year": detail.get("year") or item.get("year"),
                "rate": rate,
                "genres": _as_list(detail.get("types") or detail.get("genres")),
                "directors": _director_names(detail.get("directors")),
                "regions": _as_list(detail.get("regions")),
                "summary": str(detail.get("summary") or detail.get("intro") or "").strip(),
                "hot_rank": hot_index,
                "already_in_db": bool(douban_id and douban_id_in_db(conn, douban_id)) or bool(title and title_in_db(conn, title)),
                "duplicate_by_douban_id": bool(douban_id and douban_id_in_db(conn, douban_id)),
                "duplicate_by_title": bool(title and title_in_db(conn, title)),
            }
            payload["candidates"].append(candidate)
        payload["stats"]["candidates_returned"] = len(payload["candidates"])
        return payload
    finally:
        conn.close()


def _safe_media_type(candidate: dict) -> str:
    genres = [str(item).lower() for item in (candidate.get("genres") or [])]
    if any("动画" in genre or "anime" in genre or "animation" in genre for genre in genres):
        return "anime"
    return "movie"


def _candidate_last_context(candidate: dict) -> str:
    payload = {
        "douban_id": str(candidate.get("douban_id") or "").strip(),
        "douban_score": candidate.get("rate"),
        "media_type": _safe_media_type(candidate),
        "year": candidate.get("year"),
        "genres": ", ".join(candidate.get("genres") or []),
        "director": ", ".join(candidate.get("directors") or []),
        "country": (candidate.get("regions") or [""])[0] if candidate.get("regions") else "",
        "plot": str(candidate.get("summary") or "").strip(),
    }
    return json.dumps(payload, ensure_ascii=False)


def stage_taste_candidate(conn: sqlite3.Connection, candidate: dict) -> tuple[int, str] | None:
    title = str(candidate.get("title") or "").strip()
    douban_id = str(candidate.get("douban_id") or "")
    if not title or not douban_id:
        return None
    if douban_id_in_db(conn, douban_id) or title_in_db(conn, title):
        return None
    utils.create_title_candidates_schema(conn)
    candidate_id = int(
        utils.upsert_title_candidate(
            conn,
            title,
            normalize_title(title),
            comparison_title_key(title),
            collection="taste",
            owner="ruohe",
            source="auto_taste",
            last_context=_candidate_last_context(candidate),
        )
    )
    return candidate_id, title


def apply(decisions_file: Path, max_additions: int = MAX_ADDITIONS) -> dict:
    payload = taste_decisions.validate_decisions_payload(json.loads(decisions_file.read_text()))
    decisions = payload.get("decisions") or []
    candidates = payload.get("candidates")
    if not isinstance(candidates, list):
        candidates = collect().get("candidates", [])
    candidate_by_id = {str(c.get("douban_id") or ""): c for c in candidates if c.get("douban_id")}
    result = {
        "schema": "film_taste_apply_result.v1",
        "applied": 0,
        "skipped": 0,
        "accepted_titles": [],
        "ignored_ids": [],
        "staged_candidates": [],
    }
    conn = get_db()
    try:
        for decision in decisions:
            if result["applied"] >= max_additions:
                break
            if str(decision.get("decision") or "") != "accept":
                result["skipped"] += 1
                continue
            douban_id = str(decision.get("douban_id") or "")
            candidate = candidate_by_id.get(douban_id)
            if not candidate:
                result["ignored_ids"].append(douban_id)
                continue
            staged = stage_taste_candidate(conn, candidate)
            if staged:
                candidate_id, title = staged
                result["applied"] += 1
                result["accepted_titles"].append({
                    "douban_id": douban_id,
                    "title": title,
                    "reason": str(decision.get("reason") or "").strip(),
                })
                result["staged_candidates"].append({
                    "candidate_id": candidate_id,
                    "douban_id": douban_id,
                    "title": title,
                })
            else:
                result["skipped"] += 1
        conn.commit()
        return result
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--action", choices=["collect", "apply"], default="collect")
    parser.add_argument("--decisions-file")
    args = parser.parse_args()
    if args.action == "collect":
        print(json.dumps(collect(), ensure_ascii=False, indent=2))
        return 0
    if not args.decisions_file:
        raise SystemExit("--decisions-file is required for --action apply")
    try:
        result = apply(Path(args.decisions_file))
    except Exception as exc:
        print(json.dumps({"error": exc.__class__.__name__, "message": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
