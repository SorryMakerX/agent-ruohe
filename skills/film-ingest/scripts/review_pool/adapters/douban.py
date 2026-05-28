#!/usr/bin/env python3
"""Douban Adapter — 评分+短评+概要。
douban-cli 直接调用，search/movie/comments 三件套。"""

import json
import subprocess
import sys
import os
import re
from typing import Optional
from pathlib import Path

# 支持两种导入模式：
# 1. 正常包导入（from review_pool.adapters import douban）
# 2. Agent 直接运行时（python -c）没有包上下文，用绝对导入
try:
    from ..pool import FilmResult, Comment
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from pool import FilmResult, Comment


def search(title: str) -> list:
    """搜豆瓣 → 返回全量候选（agent 自己选）"""
    try:
        result = subprocess.run(
            ['douban', 'search', title, '--json'],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode != 0:
            return []
        data = json.loads(result.stdout)
        if not data or not isinstance(data, list):
            return []

        candidates = []
        for item in data:
            douban_id = str(item.get('id', ''))
            if not douban_id:
                continue
            abstract = item.get('abstract', '')
            country = abstract.split(' / ')[0].strip() if abstract else ''

            candidates.append(FilmResult(
                source='douban',
                external_id=douban_id,
                title=item.get('title', ''),
                year=_parse_year(item.get('year', '')),
                score=float(item.get('rating', 0)) if item.get('rating') else None,
                country=country,
            ))
        return candidates
    except Exception:
        return []


def _parse_year(value) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(str(value).split('-')[0].strip())
    except (ValueError, TypeError):
        return None


def fetch_by_id(douban_id: str) -> FilmResult | None:
    """直接用豆瓣 ID 获取详情（跳过搜索）"""
    return _fetch_detail(str(douban_id))


def _fetch_detail(douban_id: str) -> FilmResult | None:
    """通过 douban movie <id> 获取完整详情"""
    try:
        result = subprocess.run(
            ['douban', 'movie', douban_id, '--json'],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode != 0:
            return None
        detail = json.loads(result.stdout)
        if not detail or not detail.get('id'):
            return None

        # 拉短评
        raw_comments = fetch_comments(douban_id)
        comments = [Comment(
            user=c.get('user', '匿名'),
            rating=c.get('rating', 0),
            content=c.get('content', ''),
            date=c.get('date', ''),
        ) for c in raw_comments]

        # 评分
        raw_rating = detail.get('rating')
        score = None
        if isinstance(raw_rating, str):
            try:
                score = float(raw_rating)
            except ValueError:
                pass
        elif isinstance(raw_rating, (int, float)):
            score = float(raw_rating)

        return FilmResult(
            source='douban',
            external_id=douban_id,
            title=detail.get('title', ''),
            original_title=detail.get('original_title', ''),
            year=_parse_year(detail.get('year')),
            score=score,
            genres=detail.get('genres', []),
            directors=detail.get('directors', []),
            summary=detail.get('summary', ''),
            comments=comments,
            total_episodes=_parse_episodes(detail),
        )
    except Exception as e:
        print(f"[Douban] fetch_detail error: {e}")
        return None


def fetch_comments(douban_id: str, count: int = 5, pages: int = 1) -> list[dict]:
    """拉短评，支持翻页。count=每页条数 pages=翻几页。返回 [{user, rating, content, date}, ...]"""
    try:
        all_items = []
        for page in range(1, pages + 1):
            result = subprocess.run(
                ['douban', 'comments', douban_id, f'--limit={count}', f'--page={page}', '--json'],
                capture_output=True, text=True, timeout=30,
            )
            if result.returncode != 0:
                break
            data = json.loads(result.stdout)
            items = []
            if isinstance(data, dict) and 'items' in data:
                items = data['items']
            elif isinstance(data, list):
                items = data
            if not items:
                break
            all_items.extend(items[:count])

        comments = []
        for item in all_items:
            user = item.get('user')
            if isinstance(user, dict):
                user = user.get('name', '匿名')
            elif not user:
                user = '匿名'
            comments.append({
                'user': user,
                'rating': item.get('rating', 0),
                'content': item.get('content', '').strip(),
                'date': item.get('time', ''),
            })
        return comments
    except Exception:
        return []


def _parse_episodes(detail: dict) -> int:
    """尝试从豆瓣详情提取集数"""
    count = detail.get('episodes_count')
    if count:
        try:
            return int(count)
        except (ValueError, TypeError):
            pass
    return 0
