#!/usr/bin/env python3
"""Bangumi Adapter — 日漫/日剧数据（评分+中文标题+分集）"""

import json
import urllib.request
import urllib.parse
import urllib.error
from ..pool import FilmResult, Episode

BANGUMI_API = 'https://api.bgm.tv'
USER_AGENT = 'ruohe-film-tracker/1.0'
PROXY_URL = 'http://127.0.0.1:7890'
SUBJECT_TYPES = (2, 6)
MEDIA_TYPES = {2: 'anime', 6: 'jp_drama'}


def _request(path, timeout=15):
    """发送 Bangumi API 请求。直连优先，失败走代理。"""
    url = f"{BANGUMI_API}{path}"
    headers = {
        'User-Agent': USER_AGENT,
        'Accept': 'application/json',
    }

    def _try(url, proxy=False):
        if proxy:
            proxy_handler = urllib.request.ProxyHandler({
                'http': PROXY_URL, 'https': PROXY_URL
            })
            opener = urllib.request.build_opener(proxy_handler)
            req = urllib.request.Request(url, headers=headers)
            try:
                with opener.open(req, timeout=timeout) as resp:
                    return json.loads(resp.read().decode('utf-8'))
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                raise
        else:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode('utf-8'))

    # 直连
    try:
        return _try(url, proxy=False)
    except Exception:
        pass

    # 代理 fallback
    try:
        return _try(url, proxy=True)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        print(f"[Bangumi] HTTP {e.code}: {url}")
        return None
    except Exception as e:
        print(f"[Bangumi] request error: {e}")
        return None


def _subject_result(subject):
    return {
        'id': subject.get('id'),
        'name': subject.get('name'),
        'name_cn': subject.get('name_cn'),
        'type': subject.get('type'),
        'score': None,
        'date': subject.get('air_date'),
        'summary': subject.get('summary', ''),
    }


def search_subject(keyword, limit=5, retries=3):
    """搜索 Bangumi 条目，带重试"""
    import time
    query = urllib.parse.quote(keyword, safe='')
    first_subject = None
    for subject_type in SUBJECT_TYPES:
        data = None
        for attempt in range(retries):
            data = _request(
                f"/search/subject/{query}?type={subject_type}&responseGroup=small&max_results={limit}"
            )
            if data is not None:
                break
            if attempt < retries - 1:
                time.sleep(1)
        if not data or not data.get('list'):
            continue
        if first_subject is None:
            first_subject = data['list'][0]
        for subject in data['list']:
            if keyword in [subject.get('name'), subject.get('name_cn')]:
                return _subject_result(subject)
    if first_subject:
        return _subject_result(first_subject)
    return None


def get_subject(subject_id):
    """获取条目详情"""
    data = _request(f"/v0/subjects/{subject_id}")
    if not data:
        return None
    return {
        'id': data.get('id'),
        'name': data.get('name'),
        'name_cn': data.get('name_cn'),
        'type': data.get('type'),
        'score': data.get('rating', {}).get('score') if data.get('rating') else None,
        'rank': data.get('rank'),
        'summary': data.get('summary', ''),
        'date': data.get('date'),
        'episodes': data.get('total_episodes'),
        'tags': [t.get('name') for t in data.get('tags', [])],
    }


def get_episodes(subject_id, limit=100):
    """获取分集列表"""
    data = _request(f"/v0/episodes?subject_id={subject_id}&limit={limit}")
    if not data or not data.get('data'):
        return []
    return [{
        'id': ep.get('id'),
        'type': ep.get('type'),
        'episode_number': ep.get('ep'),
        'name': ep.get('name'),
        'name_cn': ep.get('name_cn'),
        'airdate': ep.get('airdate'),
        'desc': ep.get('desc', ''),
    } for ep in data['data']]


def get_calendar():
    """获取放送日历"""
    data = _request('/calendar')
    if not data:
        return []
    calendar = []
    for day in data:
        weekday = day.get('weekday', {}).get('cn', '')
        for item in day.get('items', []):
            calendar.append({
                'weekday': weekday,
                'id': item.get('id'),
                'name': item.get('name'),
                'name_cn': item.get('name_cn'),
            })
    return calendar


def enrich_film(title):
    """一站式 enrich：搜索 + 详情 + episodes"""
    subject = search_subject(title)
    if not subject:
        return None
    subject_id = subject['id']
    detail = get_subject(subject_id)
    if detail:
        subject.update(detail)
    eps = get_episodes(subject_id)
    subject['episodes_list'] = eps
    return subject


def search_candidates(title: str, limit: int = 5, retries: int = 3) -> list[dict]:
    query = urllib.parse.quote(title, safe='')
    seen: set[str] = set()
    candidates: list[dict] = []
    for subject_type in SUBJECT_TYPES:
        data = None
        for _ in range(retries):
            data = _request(
                f"/search/subject/{query}?type={subject_type}&responseGroup=small&max_results={limit}"
            )
            if data is not None:
                break
        if not data or not data.get('list'):
            continue
        for subject in data['list']:
            subject_id = str(subject.get('id') or '')
            if not subject_id or subject_id in seen:
                continue
            seen.add(subject_id)
            date_value = subject.get('air_date') or ''
            year = None
            if date_value and len(str(date_value)) >= 4:
                try:
                    year = int(str(date_value)[:4])
                except (ValueError, TypeError):
                    year = None
            candidates.append({
                'bangumi_id': subject_id,
                'title': subject.get('name_cn') or subject.get('name', ''),
                'original_title': subject.get('name', ''),
                'year': year,
                'subject_type': subject.get('type'),
            })
    return candidates


def fetch_by_id(subject_id: str | int) -> FilmResult | None:
    detail = get_subject(subject_id)
    if not detail:
        return None
    episodes_raw = get_episodes(subject_id)
    episodes = [
        Episode(
            season=1,
            number=ep.get('episode_number') or ep.get('ep', 0),
            title=ep.get('name_cn') or ep.get('name', ''),
            summary=ep.get('desc', ''),
            airdate=ep.get('airdate', ''),
        )
        for ep in episodes_raw
    ]
    bgm_type = detail.get('type', '')
    media_type = MEDIA_TYPES.get(bgm_type, 'unknown')
    year = None
    date_str = detail.get('date') or ''
    if date_str and len(str(date_str)) >= 4:
        try:
            year = int(str(date_str)[:4])
        except (ValueError, TypeError):
            year = None
    return FilmResult(
        source='bangumi',
        external_id=str(detail.get('id', '')),
        title=detail.get('name_cn') or detail.get('name', ''),
        original_title=detail.get('name', ''),
        year=year,
        score=detail.get('score'),
        genres=_filter_tags(detail.get('tags', [])),
        summary=detail.get('summary', ''),
        episodes=episodes,
        media_type=media_type,
        total_episodes=detail.get('episodes') or len(episodes),
    )


def _filter_tags(tags: list[str]) -> list[str]:
    """Filter Bangumi tags to keep only genre-like tags, removing studios/dates/formats."""
    import re
    NON_GENRE = {
        '轻小说改', '漫画改', '游戏改', '原创', '小说改', '漫改',
        'TV', '剧场版', 'OVA', 'ONA', 'WEB', 'SP',
    }
    STUDIOS = {
        'WHITEFOX', 'CloverWorks', 'WITSTUDIO', 'MAPPA', 'A-1',
        'Ufotable', 'Shaft', 'Trigger', 'MADHOUSE', 'Bones',
        'Production I.G', 'J.C.Staff', 'Silver Link', '8bit',
        'LIDENFILMS', 'Kinema Citrus', 'P.A.Works', 'Orange',
        'Science SARU', 'KyoAni', 'A-1 Pictures', 'David Production',
        'feel.', 'Lerche', 'project No.9', 'TROYCA', 'ZERO-G',
        'diomedéa', 'SILVER LINK.', 'CONNECT', 'GEEKTOYS',
        'MADHouse', 'ProductionI.G', 'SUNRISE', 'Toei Animation',
        'OLM', 'TMS Entertainment', 'Pierrot', 'Studio Pierrot',
        'Brains Base', 'XEBEC', 'GAINAX', 'Khara', 'CoMix Wave',
        'Ghibli', 'Studio Bind', 'C2C', 'ENISHIYA', 'NUT',
    }
    filtered = []
    for t in tags:
        if not t:
            continue
        if t in NON_GENRE or t in STUDIOS:
            continue
        # Year patterns: 2016年4月, 2022
        if re.match(r'^\d{4}', t):
            continue
        # All-caps studio/company names
        if t.isupper() and len(t) > 2:
            continue
        filtered.append(t)
    return filtered[:5]


def search(title: str) -> FilmResult | None:
    """搜索 Bangumi，返回统一 FilmResult（ReviewPool 接口）"""
    try:
        candidates = search_candidates(title)
        if not candidates:
            return None
        exact = [
            candidate for candidate in candidates
            if title in {candidate.get('title', ''), candidate.get('original_title', '')}
        ]
        if len(exact) != 1:
            return None
        return fetch_by_id(str(exact[0]['bangumi_id']))
    except Exception as e:
        print(f"[Bangumi] search error: {e}")
        return None
