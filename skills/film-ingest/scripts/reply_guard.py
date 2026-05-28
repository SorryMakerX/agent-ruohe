#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

try:
    from .utils import create_title_candidates_schema, upsert_title_candidate
except ImportError:
    from utils import create_title_candidates_schema, upsert_title_candidate  # type: ignore


def _default_db_path() -> Path:
    hermes_home = os.environ.get("HERMES_HOME")
    base = Path(hermes_home).expanduser() if hermes_home else (Path.home() / ".hermes")
    return (base / "data" / "film" / "film_tracker.db").resolve()


DEFAULT_DB_PATH = _default_db_path()
ENV_DB_PATH = "FILM_TRACKER_DB_PATH"
STRIP_TITLE_CHARS = "《》「」『』“”‘’"
CONTRACT_FIELDS = (
    "status",
    "title",
    "film_id",
    "candidate_id",
    "collection",
    "owner",
    "has_verified_plot",
    "evidence_level",
    "evidence_text",
    "evidence_ref",
    "allowed_reply_mode",
    "safe_user_phrase",
    "internal_note",
)


class IngestError(RuntimeError):
    pass


def normalize_title(title: str) -> str:
    stripped = str(title or "").strip().strip(STRIP_TITLE_CHARS)
    collapsed = re.sub(r"[ \t\n\r\f\v]+", " ", stripped)
    return collapsed.lower()


def comparison_title_key(title: str) -> str:
    normalized = normalize_title(title)
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", normalized.casefold())


def resolve_db_path(db_path: str | Path | None = None) -> Path:
    override = db_path or os.environ.get(ENV_DB_PATH) or DEFAULT_DB_PATH
    return Path(override).expanduser().resolve()


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = resolve_db_path(db_path)
    if not path.exists():
        raise IngestError(f"DB path does not exist: {path}")
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return row is not None


def column_names(conn: sqlite3.Connection, table: str) -> set[str]:
    if not table_exists(conn, table):
        return set()
    return {row["name"] for row in conn.execute(f"PRAGMA table_info({table})")}


def table_names(conn: sqlite3.Connection) -> set[str]:
    return {
        row["name"]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    }


def require_v8(conn: sqlite3.Connection) -> None:
    film_columns = column_names(conn, "films")
    if "films" not in table_names(conn) or "normalized_title" not in film_columns:
        raise IngestError("v8 films.normalized_title is unavailable")
    if "metadata_status" not in film_columns:
        raise IngestError("v8 films.metadata_status is unavailable")
    if not table_exists(conn, "tracking"):
        raise IngestError("v8 tracking table is unavailable")
    if not table_exists(conn, "title_candidates"):
        create_title_candidates_schema(conn)
        if conn.in_transaction:
            conn.commit()


def base_result(
    *,
    status: str,
    title: str,
    film_id: int | None,
    candidate_id: int | None,
    collection: str | None,
    owner: str | None,
    internal_note: str,
) -> dict[str, Any]:
    result = {
        "status": status,
        "title": title,
        "film_id": film_id,
        "candidate_id": candidate_id,
        "collection": collection,
        "owner": owner,
        "has_verified_plot": False,
        "evidence_level": "candidate_only",
        "evidence_text": None,
        "evidence_ref": None,
        "allowed_reply_mode": "natural_uncertainty",
        "safe_user_phrase": "这部我还没有可靠剧情记录，但我记住你提它了，先不硬说细节。",
        "internal_note": internal_note,
    }
    return {field: result[field] for field in CONTRACT_FIELDS}


def db_unavailable_result(title: str, exc: Exception) -> dict[str, Any]:
    return {
        "status": "db_unavailable",
        "title": title,
        "film_id": None,
        "candidate_id": None,
        "collection": None,
        "owner": None,
        "has_verified_plot": False,
        "evidence_level": "none",
        "evidence_text": None,
        "evidence_ref": None,
        "allowed_reply_mode": "technical_error",
        "safe_user_phrase": "我这边临时想不起可靠细节，先不硬说。",
        "internal_note": f"{exc.__class__.__name__}: {str(exc).replace(chr(10), ' ')[:160]}",
    }


def ensure_mentioned(
    title: str,
    collection: str = "watching",
    owner: str = "user",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    try:
        with connect(db_path) as conn:
            require_v8(conn)
            conn.execute("BEGIN")
            try:
                candidate_id = int(
                    upsert_title_candidate(
                        conn,
                        title,
                        normalize_title(title),
                        comparison_title_key(title),
                        collection=collection,
                        owner=owner,
                        source="user_mention",
                        last_context=None,
                    )
                )
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        return base_result(
            status="candidate_captured",
            title=title,
            film_id=None,
            candidate_id=candidate_id,
            collection=collection,
            owner=owner,
            internal_note="runtime candidate staged without touching canonical films or tracking",
        )
    except Exception as exc:
        return db_unavailable_result(title, exc)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Film ingest capture helper")
    parser.add_argument("--db-path", type=Path, default=None, help="SQLite DB path override")
    parser.add_argument("title")
    parser.add_argument("--collection", default="watching")
    parser.add_argument("--owner", default="user")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    result = ensure_mentioned(args.title, collection=args.collection, owner=args.owner, db_path=args.db_path)
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
