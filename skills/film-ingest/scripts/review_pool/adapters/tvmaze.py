#!/usr/bin/env python3
"""TVMaze Adapter — 美剧/日漫/国产动画 episode 数据
搜中文 → 搜不到自动查英文 → 再搜。结果标题保留中文。
"""

import urllib.request
import urllib.parse
import json
from ..pool import FilmResult, Episode, Comment


def search(title: str) -> FilmResult | None:
    """搜索 TVMaze。直接用传入的标题搜。"""
    candidates = search_candidates(title)
    exact = [candidate for candidate in candidates if candidate.get('title', '').casefold() == title.casefold()]
    if len(exact) != 1:
        return None
    return fetch_by_id(exact[0]['tvmaze_id'])


def search_candidates(query: str) -> list[dict]:
    try:
        q = urllib.parse.quote(query)
        url = f"https://api.tvmaze.com/search/shows?q={q}"
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode('utf-8'))
        candidates = []
        for item in data or []:
            show = item.get('show') or {}
            tvmaze_id = show.get('id')
            if tvmaze_id is None:
                continue
            premiered = show.get('premiered') or ''
            year = None
            if premiered and len(str(premiered)) >= 4:
                try:
                    year = int(str(premiered)[:4])
                except (ValueError, TypeError):
                    year = None
            candidates.append({
                'tvmaze_id': str(tvmaze_id),
                'title': show.get('name', ''),
                'year': year,
                'language': show.get('language', ''),
                'show_type': show.get('type', ''),
                'genres': show.get('genres', []),
            })
        return candidates
    except Exception as e:
        print(f"[TVMaze] search_candidates error: {e}")
        return []


def _do_search(query: str) -> FilmResult | None:
    """实际查询 TVMaze"""
    try:
        q = urllib.parse.quote(query)
        url = f"https://api.tvmaze.com/search/shows?q={q}"
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode('utf-8'))

        if not data:
            return None

        show = data[0]['show']
        tvmaze_id = show['id']
        tv_type = show.get('type', '')
        tv_lang = show.get('language', '')

        episodes = _fetch_episodes(tvmaze_id)

        if tv_type == 'Animation':
            media_type = 'anime'
        elif tv_type == 'Scripted' and tv_lang == 'Japanese':
            media_type = 'jp_drama'
        elif tv_type == 'Scripted' and tv_lang == 'English':
            media_type = 'us_drama'
        else:
            media_type = 'unknown'

        return FilmResult(
            source='tvmaze',
            external_id=str(tvmaze_id),
            title=show.get('name', ''),
            original_title=query,
            genres=show.get('genres', []),
            summary=_strip_html(show.get('summary', '')),
            episodes=episodes,
            media_type=media_type,
            total_episodes=len(episodes),
        )
    except Exception as e:
        print(f"[TVMaze] search error: {e}")
        return None


def fetch_by_id(tvmaze_id: int | str) -> FilmResult | None:
    """直接用 TVMaze ID 获取详情（跳过搜索）"""
    try:
        tid = int(tvmaze_id)
        url = f"https://api.tvmaze.com/shows/{tid}"
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            show = json.loads(resp.read().decode('utf-8'))

        tv_type = show.get('type', '')
        tv_lang = show.get('language', '')
        episodes = _fetch_episodes(tid)

        if tv_type == 'Animation':
            media_type = 'anime'
        elif tv_type == 'Scripted' and tv_lang == 'Japanese':
            media_type = 'jp_drama'
        elif tv_type == 'Scripted' and tv_lang == 'English':
            media_type = 'us_drama'
        else:
            media_type = 'unknown'

        return FilmResult(
            source='tvmaze',
            external_id=str(tid),
            title=show.get('name', ''),
            original_title='',
            genres=show.get('genres', []),
            summary=_strip_html(show.get('summary', '')),
            episodes=episodes,
            media_type=media_type,
            total_episodes=len(episodes),
        )
    except Exception as e:
        print(f"[TVMaze] fetch_by_id error: {e}")
        return None


def _fetch_episodes(tvmaze_id: int) -> list[Episode]:
    """拉取全部 episodes"""
    try:
        url = f"https://api.tvmaze.com/shows/{tvmaze_id}/episodes"
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36'
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode('utf-8'))

        return [
            Episode(
                season=ep.get('season', 1) or 1,
                number=ep.get('number', 0) or 0,
                title=ep.get('name') or '',
                summary=_strip_html(ep.get('summary') or ''),
                airdate=ep.get('airdate') or '',
            )
            for ep in data
        ]
    except Exception as e:
        print(f"[TVMaze] episodes error: {e}")
        return []


def _strip_html(text: str) -> str:
    import re
    return re.sub(r'<[^>]+>', '', text).strip()
