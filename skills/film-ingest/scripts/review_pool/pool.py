#!/usr/bin/env python3
"""
Review Pool — 结果构建
只做简单的"主源优先 + 副源补缺"，不做多源大杂烩合并。
"""

from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime


def _is_ascii(s: str) -> bool:
    return all(ord(c) < 128 for c in s)


@dataclass
class Episode:
    season: int = 1
    number: int = 0
    title: str = ''
    summary: str = ''
    airdate: str = ''


@dataclass
class Comment:
    user: str = ''
    rating: float = 0
    content: str = ''
    date: str = ''


@dataclass
class FilmResult:
    """Adapter 搜索结果统一格式"""
    source: str                        # 'tvmaze' | 'bangumi' | 'douban' | 'baike'
    external_id: str = ''
    title: str = ''
    original_title: str = ''
    year: Optional[int] = None
    score: Optional[float] = None
    genres: list = field(default_factory=list)
    directors: list = field(default_factory=list)
    summary: str = ''
    country: str = ''                  # 国家/地区，从豆瓣 abstract 提取
    episodes: list = field(default_factory=list)
    comments: list = field(default_factory=list)
    media_type: str = 'unknown'
    total_episodes: int = 0


def build_result(primary: FilmResult, secondary: list = None, original_title: str = '') -> dict | None:
    """
    构建最终结果：主源为主体，副源只补缺失字段。
    返回供 film-tracker canonical enrichment path 使用的统一结果 dict。
    """
    if not primary:
        return None

    result = {
        'source': primary.source,
        'external_id': primary.external_id,
        'title': primary.title,
        'original_title': primary.original_title or primary.title,
        'year': primary.year,
        'score': primary.score,
        'genres': ', '.join(primary.genres) if primary.genres else None,
        'directors': ', '.join(primary.directors) if primary.directors else None,
        'summary': primary.summary,
        'country': getattr(primary, 'country', ''),
        'episodes': primary.episodes,
        'comments': primary.comments,
        'media_type': primary.media_type,
        'total_episodes': primary.total_episodes or len(primary.episodes),
        'scores': {},
    }

    # Bangumi 主源：external_id 也要存为 bangumi_id（merge_enrichment 靠它写入），score 也写入 scores.bangumi
    if primary.source == 'bangumi':
        result['bangumi_id'] = primary.external_id
        if primary.score:
            result['scores']['bangumi'] = primary.score

    if primary.source == 'tvmaze' and primary.external_id:
        result['tvmaze_id'] = int(primary.external_id)
        if primary.score:
            result['scores']['tvmaze'] = primary.score

    # 副源补缺
    if secondary:
        for sec in secondary:
            if sec.source == 'bangumi':
                if sec.score:
                    result['scores']['bangumi'] = sec.score
                    if not result['score']:
                        result['score'] = sec.score
                # 主源(douban)没 episodes → 从 Bangumi 补
                if not result['episodes'] and sec.episodes:
                    result['episodes'] = sec.episodes
                    result['total_episodes'] = sec.total_episodes or len(sec.episodes)
                # 主源 douban 的 media_type 是 unknown → 用 Bangumi 的
                if result.get('media_type') == 'unknown' and sec.media_type != 'unknown':
                    result['media_type'] = sec.media_type
                # 传 bangumi_id
                if sec.external_id:
                    result['bangumi_id'] = sec.external_id

            elif sec.source == 'tvmaze':
                if sec.score:
                    result['scores']['tvmaze'] = sec.score
                    if not result['score']:
                        result['score'] = sec.score
                # 主源(douban)没 episodes → 从 TVMaze 补
                if not result['episodes'] and sec.episodes:
                    result['episodes'] = sec.episodes
                    result['total_episodes'] = sec.total_episodes or len(sec.episodes)
                # 传 tvmaze_id 给 canonical tracking/enrichment path
                if sec.external_id:
                    result['tvmaze_id'] = int(sec.external_id)
                # 主源 douban 的 media_type 是 unknown → 用 TVMaze 的
                if result.get('media_type') == 'unknown' and sec.media_type != 'unknown':
                    result['media_type'] = sec.media_type

            # 豆瓣：补评分/短评/概要
            elif sec.source == 'douban':
                if sec.score:
                    result['scores']['douban'] = sec.score
                    if not result['score']:
                        result['score'] = sec.score
                if not result['summary'] and sec.summary:
                    result['summary'] = sec.summary
                if not result['genres'] and sec.genres:
                    result['genres'] = ', '.join(sec.genres)
                if not result['directors'] and sec.directors:
                    result['directors'] = ', '.join(sec.directors)
                if sec.comments:
                    seen = set()
                    unique = []
                    for c in sec.comments + result.get('comments', []):
                        if c.content not in seen:
                            seen.add(c.content)
                            unique.append(c)
                    result['comments'] = unique[:10]

    # 标题优先用中文：适配器返回英文 → 用用户原始中文输入
    if original_title and not _is_ascii(original_title) and _is_ascii(result['title']):
        result['title'] = original_title

    # 播出日期计算
    today = datetime.now().strftime('%Y-%m-%d')
    eps = [e for e in result['episodes'] if e.airdate]
    eps.sort(key=lambda e: e.airdate)
    result['last_air_date'] = None
    result['next_air_date'] = None
    if eps:
        past = [e for e in eps if e.airdate <= today]
        if past:
            result['last_air_date'] = past[-1].airdate
        future = [e for e in eps if e.airdate > today]
        if future:
            result['next_air_date'] = future[0].airdate

    result['current_episode'] = len([e for e in result['episodes']
                                     if e.airdate and e.airdate <= today])

    return result
