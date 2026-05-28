#!/usr/bin/env python3
"""Review Pool — douban 统一入口，按国家分流补源"""

from .pool import build_result
from .adapters import tvmaze, bangumi, douban


def _has_episode_hint(text: str) -> bool:
    text = text or ''
    markers = ['第', '季', '集', 's1', 's2', 's3', 'season', 'ep', 'episode']
    lowered = text.lower()
    return any(m in lowered for m in markers)


def _should_try_tvmaze(title: str, eng: str = '') -> bool:
    return bool(eng) or _has_episode_hint(title)


def _is_chinese(country: str) -> bool:
    """国产：中国大陆/中国/香港/台湾/澳门"""
    return any(k in country for k in ['中国', '香港', '台湾', '澳门'])


def _is_japanese(country: str) -> bool:
    return '日本' in country


def _is_western(country: str) -> bool:
    """欧美：美/英/法/德/意/加/澳/西"""
    return any(k in country for k in [
        '美国', '英国', '法国', '德国', '意大利', '加拿大', '澳大利亚', '西班牙',
        'USA', 'UK',
    ])


def search_candidates(title: str, eng: str = '') -> list[dict]:
    """搜豆瓣 → 返回全量候选的轻量摘要（供 agent 选片）。
    
    返回 [{"douban_id": "xxx", "title": "xxx", "year": 2020, "abstract": "日本 / 动画 / ..."}, ...]
    agent 根据标题/年份/类型选最佳条目，然后 enrich 用 fetch_by_id 拉详情。
    """
    candidates = douban.search(title)
    if not candidates:
        return []
    return [
        {
            "douban_id": c.external_id,
            "title": c.title,
            "year": c.year,
            "score": c.score,
            "country": c.country,
        }
        for c in candidates
    ]


def search_source_candidates(title: str, eng: str = '') -> dict[str, list[dict]]:
    tv_title = eng or title
    return {
        'douban': search_candidates(title, eng=eng),
        'bangumi': bangumi.search_candidates(title),
        'tvmaze': tvmaze.search_candidates(tv_title) if _should_try_tvmaze(title, eng) else [],
    }


def _source_search_hints(title: str, eng: str = '') -> dict[str, dict[str, object]]:
    return {
        'douban': {'searched': True, 'reason': 'primary identity source'},
        'bangumi': {'searched': True, 'reason': 'existing Japanese anime/drama candidate source'},
        'tvmaze': {
            'searched': _should_try_tvmaze(title, eng),
            'reason': 'English/original title or episode-shaped query available' if _should_try_tvmaze(title, eng) else 'no English/original title or episode hint',
        },
    }


def _normalize_candidate_row(source: str, row: dict[str, object], searched_by: str) -> dict[str, object]:
    source_id = row.get(f'{source}_id')
    return {
        'source': source,
        'source_id': str(source_id) if source_id not in (None, '') else '',
        'id_field': f'{source}_id',
        'title': row.get('title') or '',
        'original_title': row.get('original_title') or None,
        'year': row.get('year'),
        'score': row.get('score'),
        'country': row.get('country') or None,
        'language': row.get('language') or None,
        'show_type': row.get('show_type') or None,
        'subject_type': row.get('subject_type'),
        'genres': list(row.get('genres', [])) if isinstance(row.get('genres'), list) else [],
        'searched_by': [searched_by],
    }


def _identity_hint(source: str, row: dict[str, object]) -> dict[str, object] | None:
    source_id = row.get(f'{source}_id')
    if not source_id:
        return None

    if source == 'douban':
        country = str(row.get('country') or '')
        if _is_japanese(country):
            return {
                'source': source,
                'source_id': str(source_id),
                'hint': 'japanese',
                'suggested_secondary_sources': ['bangumi'],
                'reason': 'Douban country matched Japanese routing helper',
            }
        if _is_western(country):
            return {
                'source': source,
                'source_id': str(source_id),
                'hint': 'western',
                'suggested_secondary_sources': ['tvmaze'],
                'reason': 'Douban country matched western routing helper',
            }
        if _is_chinese(country):
            return {
                'source': source,
                'source_id': str(source_id),
                'hint': 'chinese',
                'suggested_secondary_sources': [],
                'reason': 'Douban country matched Chinese routing helper',
            }
        return None

    if source == 'bangumi':
        subject_type = row.get('subject_type')
        hint = 'japanese'
        reason = 'Bangumi candidate implies Japanese anime/drama source'
        if subject_type == 2:
            reason = 'Bangumi subject_type=2 suggests anime candidate'
        elif subject_type == 6:
            reason = 'Bangumi subject_type=6 suggests Japanese drama candidate'
        return {
            'source': source,
            'source_id': str(source_id),
            'hint': hint,
            'suggested_secondary_sources': ['douban'],
            'reason': reason,
        }

    if source == 'tvmaze':
        language = str(row.get('language') or '')
        show_type = str(row.get('show_type') or '')
        return {
            'source': source,
            'source_id': str(source_id),
            'hint': 'western' if language == 'English' else 'tv_series',
            'suggested_secondary_sources': ['douban'],
            'reason': f'TVMaze candidate language={language or "unknown"} show_type={show_type or "unknown"}',
        }

    return None


def build_search_term_payload(title: str, eng: str = '') -> dict[str, object]:
    source_candidates = search_source_candidates(title, eng=eng)
    candidate_rows: list[dict[str, object]] = []
    identity_hints: list[dict[str, object]] = []
    for source_name, rows in source_candidates.items():
        for row in rows:
            normalized = _normalize_candidate_row(source_name, row, title)
            if not normalized['source_id']:
                continue
            candidate_rows.append(normalized)
            hint = _identity_hint(source_name, row)
            if hint is not None:
                identity_hints.append(hint)
    return {
        'query': title,
        'routing_hints': {
            'source_search': _source_search_hints(title, eng),
            'identity_hints': identity_hints,
        },
        'candidate_rows': candidate_rows,
    }


def survey(title: str, eng: str = '', douban_id: str = '', bangumi_id: str = '', tvmaze_id: str = '') -> dict:
    """Agent survey: search all sources, return raw results. No routing, no gating.

    Agent receives full visibility into what every source returned,
    then makes its own decision about which sources to enrich from.

    Returns:
        {
            'douban': {'found': bool, 'id': str, 'title': str, 'year': int, 'country': str, ...},
            'bangumi': {'found': bool, 'candidates': [...]},
            'tvmaze': {'found': bool, 'candidates': [...]},
            'hints': {'has_english_title': bool, 'eng': str, ...}
        }
    """
    results = {}

    # --- Douban ---
    if douban_id:
        db = douban.fetch_by_id(douban_id)
        if db:
            country = ''
            try:
                hits = douban.search(title)
                match = next((h for h in hits if getattr(h, 'external_id', '') == douban_id), None)
                if match:
                    country = getattr(match, 'country', '') or ''
            except Exception:
                pass
            results['douban'] = {
                'found': True, 'id': douban_id,
                'title': db.title, 'year': db.year, 'country': country,
                'score': db.score, 'genres': ', '.join(db.genres) if db.genres else '',
                'media_type': getattr(db, 'media_type', 'unknown'),
                'has_episodes': bool(getattr(db, 'episodes', None)),
            }
        else:
            results['douban'] = {'found': False, 'id': douban_id, 'error': 'fetch_by_id returned None'}
    else:
        try:
            candidates = douban.search(title)
            results['douban'] = {
                'found': len(candidates) > 0,
                'candidates': [
                    {'id': c.external_id, 'title': c.title, 'year': c.year,
                     'country': getattr(c, 'country', '') or ''}
                    for c in (candidates or [])[:5]
                ],
            }
        except Exception:
            results['douban'] = {'found': False, 'error': 'search failed'}

    # --- Bangumi ---
    try:
        if bangumi_id:
            bgm = bangumi.fetch_by_id(bangumi_id)
            results['bangumi'] = {
                'found': bgm is not None, 'id': bangumi_id,
                'title': bgm.title if bgm else '',
                'has_episodes': bool(getattr(bgm, 'episodes', None)) if bgm else False,
            }
        else:
            bgm_cands = bangumi.search_candidates(title)
            results['bangumi'] = {
                'found': len(bgm_cands) > 0,
                'candidates': [
                    {'id': str(c.get('bangumi_id', '')), 'title': c.get('title', ''),
                     'title_cn': c.get('title_cn', ''), 'subject_type': c.get('subject_type')}
                    for c in (bgm_cands or [])[:5]
                ],
            }
    except Exception:
        results['bangumi'] = {'found': False, 'error': 'search failed'}

    # --- TVMaze ---
    search_term = eng or title
    try:
        if tvmaze_id:
            tv = tvmaze.fetch_by_id(tvmaze_id)
            results['tvmaze'] = {
                'found': tv is not None, 'id': tvmaze_id,
                'title': tv.title if tv else '',
                'has_episodes': bool(getattr(tv, 'episodes', None)) if tv else False,
                'total_episodes': getattr(tv, 'total_episodes', 0) if tv else 0,
            }
        else:
            tv_cands = tvmaze.search_candidates(search_term)
            results['tvmaze'] = {
                'found': len(tv_cands) > 0,
                'candidates': [
                    {'id': str(c.get('tvmaze_id', '')), 'title': c.get('title', ''),
                     'year': c.get('year'), 'language': c.get('language', '')}
                    for c in (tv_cands or [])[:5]
                ],
            }
    except Exception:
        results['tvmaze'] = {'found': False, 'error': 'search failed'}

    results['hints'] = {
        'douban_country': results.get('douban', {}).get('country', ''),
        'has_english_title': bool(eng),
        'eng': eng or '',
    }
    return results


def search_all(title: str, eng: str = '', douban_id: str = '', bangumi_id: str = '', tvmaze_id: str = '') -> dict | None:
    """
    title: 中文片名（用于 douban/bangumi 搜索）
    eng: 英文/原文名（用于 TVMaze 搜索）
    douban_id: 如果已确认豆瓣 ID，跳过 search 直接用 fetch_by_id

    Legacy auto-routing path — kept for backward compatibility.
    Prefer agent-driven survey() + explicit source selection for new flows.
    """
    # 1. 豆瓣先搜（或直接用指定 ID）
    if douban_id:
        db = douban.fetch_by_id(douban_id)
        if db:
            search_hits = douban.search(title)
            selected = next((hit for hit in search_hits if getattr(hit, 'external_id', '') == douban_id), None)
            if selected is not None:
                db.country = getattr(selected, 'country', '')
    else:
        db = None

    if db:
        country = getattr(db, 'country', '')
        secondary = []

        if _is_western(country):
            if tvmaze_id:
                tv = tvmaze.fetch_by_id(tvmaze_id)
                if tv:
                    secondary.append(tv)

        if _is_japanese(country):
            if bangumi_id:
                bgm = bangumi.fetch_by_id(bangumi_id)
                if bgm:
                    secondary.append(bgm)

        return build_result(db, secondary, title)

    if bangumi_id and tvmaze_id:
        return None

    if bangumi_id:
        bgm = bangumi.fetch_by_id(bangumi_id)
        if bgm:
            return build_result(bgm, [], title)

    if tvmaze_id:
        tv = tvmaze.fetch_by_id(tvmaze_id)
        if tv:
            return build_result(tv, [], title)

    return None
