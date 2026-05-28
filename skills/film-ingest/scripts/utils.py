#!/usr/bin/env python3
"""
Film Tracker Utilities
数据库连接、三源同步、通用工具
"""

import sqlite3
import json
import sys
import os
import subprocess
import urllib.request
import urllib.parse
from pathlib import Path
from datetime import datetime

try:
    from .quality import upsert_episode
except ImportError:
    from quality import upsert_episode

# 三源适配器(按需加载，不阻塞基础功能)
# Cron 用的适配器（从 review_pool 导入）
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from review_pool.adapters import douban as douban_adapter
    ROUTER_READY = True
except Exception:
    ROUTER_READY = False

def _default_db_path() -> Path:
    hermes_home = os.environ.get("HERMES_HOME")
    base = Path(hermes_home).expanduser() if hermes_home else (Path.home() / ".hermes")
    return (base / "data" / "film" / "film_tracker.db").resolve()


DB_PATH = _default_db_path()

TITLE_CANDIDATE_SCHEMA = """
CREATE TABLE IF NOT EXISTS title_candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    raw_title TEXT NOT NULL,
    normalized_title TEXT NOT NULL,
    comparison_key TEXT NOT NULL,
    collection TEXT NOT NULL CHECK(collection IN ('taste','watching')),
    owner TEXT NOT NULL DEFAULT 'user' CHECK(owner IN ('ruohe','user')),
    source TEXT NOT NULL DEFAULT 'user_mention',
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','needs_review','rejected','promoted','failed')),
    mention_count INTEGER NOT NULL DEFAULT 1,
    first_seen_at TEXT DEFAULT (datetime('now')),
    last_seen_at TEXT DEFAULT (datetime('now')),
    last_context TEXT,
    proposed_film_id INTEGER REFERENCES films(id) ON DELETE SET NULL,
    promoted_film_id INTEGER REFERENCES films(id) ON DELETE SET NULL,
    promotion_reason TEXT,
    llm_decision_json TEXT,
    error TEXT,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT DEFAULT (datetime('now'))
)
"""
TITLE_CANDIDATE_INDEX_STATEMENTS = [
    "CREATE INDEX IF NOT EXISTS idx_title_candidates_identity ON title_candidates(normalized_title, collection, owner)",
    "CREATE INDEX IF NOT EXISTS idx_title_candidates_comparison_key ON title_candidates(comparison_key)",
    "CREATE INDEX IF NOT EXISTS idx_title_candidates_status_updated ON title_candidates(status, updated_at)",
    "CREATE INDEX IF NOT EXISTS idx_title_candidates_promoted_film ON title_candidates(promoted_film_id)",
    """
    CREATE UNIQUE INDEX IF NOT EXISTS idx_title_candidates_active_unique
    ON title_candidates(comparison_key, collection, owner, source)
    WHERE status IN ('pending','failed','needs_review')
    """,
]

def create_title_candidates_schema(conn):
    """Create observation-only title candidate schema and active idempotency indexes."""
    conn.execute(TITLE_CANDIDATE_SCHEMA)
    for statement in TITLE_CANDIDATE_INDEX_STATEMENTS:
        conn.execute(statement)


def upsert_title_candidate(conn, raw_title, normalized_title, comparison_key, collection='watching', owner='user', source='user_mention', last_context=None):
    existing = conn.execute(
        """
        SELECT id, mention_count, raw_title
        FROM title_candidates
        WHERE comparison_key = ?
          AND collection = ?
          AND owner = ?
          AND source = ?
          AND status IN ('pending','failed','needs_review')
        ORDER BY CASE status WHEN 'pending' THEN 0 WHEN 'failed' THEN 1 ELSE 2 END, updated_at DESC, id DESC
        LIMIT 1
        """,
        (comparison_key, collection, owner, source),
    ).fetchone()
    if existing is not None:
        conn.execute(
            """
            UPDATE title_candidates
            SET mention_count = ?,
                last_seen_at = datetime('now'),
                last_context = ?,
                raw_title = CASE
                    WHEN COALESCE(raw_title, '') = '' THEN ?
                    ELSE raw_title
                END,
                status = CASE WHEN status = 'failed' THEN 'pending' ELSE status END,
                updated_at = datetime('now')
            WHERE id = ?
            """,
            (int(existing['mention_count']) + 1, last_context, raw_title, int(existing['id'])),
        )
        return int(existing['id'])
    row = conn.execute(
        """
        INSERT INTO title_candidates (
            raw_title, normalized_title, comparison_key, collection, owner, source, status,
            mention_count, first_seen_at, last_seen_at, last_context, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, 'pending', 1, datetime('now'), datetime('now'), ?, datetime('now'))
        RETURNING id
        """,
        (raw_title, normalized_title, comparison_key, collection, owner, source, last_context),
    ).fetchone()
    return int(row[0])

def init_db():
    """Ensure a fresh DB uses the canonical v8 schema."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS films (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            normalized_title TEXT NOT NULL,
            original_title TEXT,
            year INTEGER,
            country TEXT DEFAULT '',
            genres TEXT,
            director TEXT,
            plot TEXT,
            media_type TEXT DEFAULT 'unknown',
            douban_id TEXT,
            tvmaze_id INTEGER,
            bangumi_id TEXT,
            douban_score REAL,
            bangumi_score REAL,
            douban_snippets TEXT,
            metadata_status TEXT NOT NULL DEFAULT 'title_only',
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now'))
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS tracking (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            film_id INTEGER NOT NULL REFERENCES films(id) ON DELETE CASCADE,
            collection TEXT NOT NULL CHECK(collection IN ('taste','watching')),
            owner TEXT NOT NULL DEFAULT 'user' CHECK(owner IN ('ruohe','user')),
            status TEXT NOT NULL DEFAULT 'tracking' CHECK(status IN ('tracking','watched')),
            current_episode INTEGER DEFAULT 0,
            total_episodes INTEGER DEFAULT 0,
            notified_episode INTEGER DEFAULT 0,
            last_air_date TEXT,
            next_air_date TEXT,
            source TEXT NOT NULL DEFAULT 'manual' CHECK(source IN ('seed','user_mention','manual','douban','bangumi','tvmaze','auto_taste')),
            created_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT DEFAULT (datetime('now')),
            UNIQUE(film_id, collection, owner)
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS episodes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            film_id INTEGER NOT NULL,
            season INTEGER DEFAULT 1,
            episode_number INTEGER NOT NULL,
            title TEXT,
            summary TEXT,
            airdate TEXT,
            source TEXT DEFAULT 'unknown',
            language TEXT DEFAULT 'unknown',
            FOREIGN KEY (film_id) REFERENCES films(id),
            UNIQUE(film_id, season, episode_number)
        )
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_films_title ON films(title)
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_films_type ON films(media_type)
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_films_normalized_title ON films(normalized_title)
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_films_bangumi ON films(bangumi_id)
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_tracking_collection_owner ON tracking(collection, owner)
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_tracking_status ON tracking(status)
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_episodes_film ON episodes(film_id)
    ''')
    create_title_candidates_schema(conn)
    conn.commit()
    conn.close()
    print("[OK] Database initialized")


def get_db():
    """获取数据库连接"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not DB_PATH.exists():
        init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_mentioned(title, collection='watching', owner='user', db_path=None):
    """Lightweight title-only mention capture from reply_guard."""
    try:
        from .reply_guard import ensure_mentioned as _ensure_mentioned
    except ImportError:
        from reply_guard import ensure_mentioned as _ensure_mentioned
    return _ensure_mentioned(title, collection=collection, owner=owner, db_path=db_path)


# ─── TVMaze / Bangumi fetch helpers ───

def search_tvmaze_show(title):
    """搜索 TVMaze，返回最佳匹配的 show 信息"""
    try:
        query = urllib.parse.quote(title)
        url = f"https://api.tvmaze.com/search/shows?q={query}"
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode('utf-8'))
        if not data:
            return None
        # 取第一个结果
        show = data[0]['show']
        return {
            'id': show['id'],
            'name': show['name'],
            'type': show.get('type', ''),
            'language': show.get('language', ''),
            'genres': show.get('genres', []),
            'status': show.get('status', ''),
            'runtime': show.get('runtime'),
            'premiered': show.get('premiered'),
            'summary': show.get('summary', ''),
            'image': show.get('image', {}).get('medium') if show.get('image') else None,
        }
    except Exception as e:
        print(f"[TVMaze] search error: {e}")
        return None


def fetch_tvmaze_episodes(tvmaze_id):
    """获取某 show 的所有 episodes"""
    try:
        url = f"https://api.tvmaze.com/shows/{tvmaze_id}/episodes"
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode('utf-8'))
        episodes = []
        for ep in data:
            episodes.append({
                'season': ep.get('season', 1),
                'episode_number': ep.get('number', 0),
                'title': ep.get('name', ''),
                'summary': ep.get('summary', ''),
                'airdate': ep.get('airdate', ''),
            })
        return episodes
    except Exception as e:
        print(f"[TVMaze] episodes error: {e}")
        return []


def fetch_tvmaze_show_info(tvmaze_id):
    """获取 show 完整信息"""
    try:
        url = f"https://api.tvmaze.com/shows/{tvmaze_id}"
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            show = json.loads(resp.read().decode('utf-8'))
        return {
            'id': show['id'],
            'name': show['name'],
            'type': show.get('type', ''),
            'language': show.get('language', ''),
            'genres': show.get('genres', []),
            'status': show.get('status', ''),
            'runtime': show.get('runtime'),
            'premiered': show.get('premiered'),
            'summary': show.get('summary', ''),
            'image': show.get('image', {}).get('medium') if show.get('image') else None,
        }
    except Exception as e:
        print(f"[TVMaze] show info error: {e}")
        return None


def sync_episodes_to_db(film_id, tvmaze_id):
    """将 TVMaze episodes 写入数据库"""
    episodes = fetch_tvmaze_episodes(tvmaze_id)
    if not episodes:
        return 0
    conn = get_db()
    cursor = conn.cursor()
    inserted = 0
    for ep in episodes:
        upsert_episode(cursor, film_id, {
            'season': ep['season'],
            'episode_number': ep['episode_number'],
            'title': ep['title'],
            'summary': ep['summary'],
            'airdate': ep['airdate'],
            'source': 'tvmaze',
            'language': 'en',
        })
        inserted += 1
    conn.commit()
    conn.close()
    return inserted


def _fetch_bangumi_episodes(bangumi_id: str) -> list[dict]:
    """通过 Bangumi API 获取 episodes"""
    try:
        import urllib.request, urllib.error, json
        PROXY = 'http://127.0.0.1:7890'
        url = f'https://api.bgm.tv/v0/episodes?subject_id={bangumi_id}&limit=200'
        headers = {'User-Agent': 'ruohe-film-tracker/1.0', 'Accept': 'application/json'}

        def _try(proxy=False):
            if proxy:
                h = urllib.request.ProxyHandler({'http': PROXY, 'https': PROXY})
                opener = urllib.request.build_opener(h)
                req = urllib.request.Request(url, headers=headers)
                with opener.open(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
            else:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
            return data

        data = None
        try:
            data = _try(proxy=False)
        except Exception:
            try:
                data = _try(proxy=True)
            except Exception as e:
                print(f'[Bangumi] episodes error: {e}')
                return []

        if not data or not data.get('data'):
            return []
        return [{
            'episode_number': ep.get('ep', 0),
            'title': ep.get('name_cn') or ep.get('name', ''),
            'summary': ep.get('desc', ''),
            'airdate': ep.get('airdate', ''),
        } for ep in data['data']]
    except Exception as e:
        print(f'[Bangumi] _fetch_bangumi_episodes error: {e}')
        return []


def get_episodes(film_id):
    """获取某 film 的所有 episodes"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM episodes WHERE film_id = ? ORDER BY season, episode_number
    ''', (film_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_film_by_title(title, film_type=None):
    """v8-compatible film lookup by exact title or normalized title."""
    del film_type
    normalized = str(title or "").strip().strip("《》「」『』“”‘’")
    normalized = " ".join(normalized.split()).lower()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        '''
        SELECT * FROM films
        WHERE title = ? OR normalized_title = ?
        ORDER BY updated_at DESC, id DESC
        LIMIT 1
        ''',
        (title, normalized),
    )
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def get_tracking_list():
    """Return v8 watching rows in active tracking state."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        '''
        SELECT f.*, t.collection, t.owner, t.status AS tracking_status,
               t.current_episode, t.total_episodes, t.notified_episode,
               t.last_air_date, t.next_air_date, t.source,
               t.created_at AS tracking_created_at, t.updated_at AS tracking_updated_at
        FROM tracking t
        JOIN films f ON f.id = t.film_id
        WHERE t.collection = 'watching' AND t.owner = 'user' AND t.status = 'tracking'
        ORDER BY t.updated_at DESC, t.id DESC
        '''
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_to_watching(title, original_title=None, eng=None, douban_id=None):
    """Deprecated compatibility wrapper.

    Normal runtime title capture must go through the canonical v8 helper path
    (`ensure_mentioned`). This name remains only so old
    callers do not crash immediately during transition.
    """
    del original_title, eng, douban_id
    result = ensure_mentioned(title, collection='watching', owner='user')
    return result.get('film_id') is not None


def get_unnotified_updates():
    """Compatibility wrapper for active v8 unnotified updates."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        '''
        SELECT f.id, f.title, t.current_episode, t.notified_episode, t.total_episodes, f.media_type
        FROM tracking t
        JOIN films f ON f.id = t.film_id
        WHERE t.collection = 'watching' AND t.owner = 'user'
          AND t.status = 'tracking' AND t.current_episode > t.notified_episode
        ORDER BY f.title
        '''
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_notified(film_id, episode=None):
    """Compatibility wrapper that updates v8 tracking.notified_episode."""
    conn = get_db()
    cursor = conn.cursor()
    if episode is None:
        cursor.execute(
            '''
            UPDATE tracking
            SET notified_episode = current_episode, updated_at = ?
            WHERE film_id = ? AND collection = 'watching' AND owner = 'user'
            ''',
            (datetime.now().isoformat(), film_id),
        )
    else:
        cursor.execute(
            '''
            UPDATE tracking
            SET notified_episode = ?, updated_at = ?
            WHERE film_id = ? AND collection = 'watching' AND owner = 'user'
            ''',
            (episode, datetime.now().isoformat(), film_id),
        )
    conn.commit()
    conn.close()


def note_episode(film_id, episode_number, note):
    """记录某集的 note（用于国产动画等无剧情源的内容）"""
    conn = get_db()
    cursor = conn.cursor()
    upsert_episode(cursor, film_id, {
        'season': 1,
        'episode_number': episode_number,
        'title': f'第{episode_number}集',
        'summary': note,
        'airdate': datetime.now().strftime('%Y-%m-%d'),
        'source': 'manual',
        'language': 'zh',
    })
    conn.commit()
    conn.close()


# ─── 豆瓣评论拉取 ───

def refresh_douban_comments(film_id, douban_id):
    """拉取最新豆瓣短评并合并到 douban_snippets"""
    if not ROUTER_READY or not douban_id:
        return False
    try:
        new_snippets = douban_adapter.fetch_comments(douban_id, count=5, pages=2)
        if not new_snippets:
            return False
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT douban_snippets FROM films WHERE id = ?', (film_id,))
        row = cursor.fetchone()
        existing = []
        if row and row['douban_snippets']:
            try:
                existing = json.loads(row['douban_snippets'])
            except:
                existing = []
        # 合并去重
        seen = set(s.get('content', '') for s in existing)
        merged = existing[:]
        for s in new_snippets:
            if s.get('content', '') not in seen:
                merged.append(s)
                seen.add(s['content'])
        # 保持最多 10 条
        merged = merged[:10]
        cursor.execute('''
            UPDATE films SET douban_snippets = ?, updated_at = ? WHERE id = ?
        ''', (json.dumps(merged, ensure_ascii=False), datetime.now().isoformat(), film_id))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"[Douban] refresh comments error: {e}")
        return False


def refresh_all_comments():
    """为所有有 douban_id 的影片刷新评论"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, title, douban_id FROM films WHERE douban_id IS NOT NULL')
    rows = cursor.fetchall()
    conn.close()
    refreshed = 0
    for row in rows:
        if refresh_douban_comments(row['id'], row['douban_id']):
            refreshed += 1
            print(f"[Douban] Refreshed comments for '{row['title']}'")
    return refreshed


if __name__ == '__main__':
    init_db()
