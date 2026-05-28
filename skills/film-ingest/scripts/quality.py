#!/usr/bin/env python3
"""Summary quality and conservative episode merge helpers."""

import re
import sqlite3


_PROMO_SUMMARY_PATTERNS = [
    r'@voughtnews',
    r'available exclusively',
    r'special report',
    r'body spray',
    r'popcorn bucket',
    r'in this house, we believe',
    r'warning:\s*exercise caution',
    r'attention\s+freedom\s+campers',
    r'tonight at \d',
]


def _clean_summary(summary: str) -> str:
    if not summary:
        return ''
    text = re.sub(r'<[^>]+>', '', str(summary))
    return ' '.join(text.split()).strip()


def is_reliable_summary(summary: str) -> bool:
    text = _clean_summary(summary)
    if not text:
        return False
    if len(text) < 50:
        return False
    lowered = text.lower()
    return not any(re.search(pattern, lowered) for pattern in _PROMO_SUMMARY_PATTERNS)


def _merge_episode_record(existing: sqlite3.Row | None, new_data: dict) -> dict:
    existing_summary = _clean_summary(existing['summary']) if existing else ''
    new_summary = _clean_summary(new_data.get('summary', ''))

    existing_reliable = is_reliable_summary(existing_summary)
    new_reliable = is_reliable_summary(new_summary)

    if existing_reliable and not new_reliable:
        summary = existing_summary
        source = existing['source']
        language = existing['language']
    elif new_reliable:
        summary = new_summary
        source = new_data.get('source', existing['source'] if existing else 'unknown')
        language = new_data.get('language', existing['language'] if existing else 'unknown')
    else:
        summary = existing_summary if existing_reliable else ''
        source = existing['source'] if existing and summary else new_data.get('source', 'unknown')
        language = existing['language'] if existing and summary else new_data.get('language', 'unknown')

    title = new_data.get('title') or (existing['title'] if existing else '')
    airdate = new_data.get('airdate') or (existing['airdate'] if existing else '')
    season = int(new_data.get('season', existing['season'] if existing else 1) or 1)
    episode_number = int(new_data.get('episode_number', existing['episode_number'] if existing else 0) or 0)

    return {
        'season': season,
        'episode_number': episode_number,
        'title': title,
        'summary': summary,
        'airdate': airdate,
        'source': source,
        'language': language,
    }


def upsert_episode(cursor, film_id: int, new_data: dict):
    cursor.execute(
        '''
        SELECT season, episode_number, title, summary, airdate, source, language
        FROM episodes
        WHERE film_id = ? AND season = ? AND episode_number = ?
        ''',
        (film_id, new_data.get('season', 1), new_data.get('episode_number', 0)),
    )
    existing = cursor.fetchone()
    merged = _merge_episode_record(existing, new_data)
    if existing:
        cursor.execute(
            '''
            UPDATE episodes
            SET title = ?, summary = ?, airdate = ?, source = ?, language = ?
            WHERE film_id = ? AND season = ? AND episode_number = ?
            ''',
            (
                merged['title'], merged['summary'], merged['airdate'], merged['source'], merged['language'],
                film_id, merged['season'], merged['episode_number'],
            ),
        )
    else:
        cursor.execute(
            '''
            INSERT INTO episodes
            (film_id, season, episode_number, title, summary, airdate, source, language)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''',
            (
                film_id, merged['season'], merged['episode_number'], merged['title'],
                merged['summary'], merged['airdate'], merged['source'], merged['language'],
            ),
        )
