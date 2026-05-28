#!/usr/bin/env python3
"""Recap fallback helpers for film-tracker."""

from __future__ import annotations

import html
import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

DEN_OF_GEEK_PROXY = "http://127.0.0.1:7890"
DEN_OF_GEEK_API = "https://www.denofgeek.com/wp-json/wp/v2/posts"
DEN_OF_GEEK_CATEGORY = "770"


def _strip_html(value: str) -> str:
    text = re.sub(r"<[^>]+>", " ", value or "")
    return " ".join(html.unescape(text).split())


def _meaningful_tokens(show: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", show.lower())
    stop_words = {"a", "an", "and", "of", "the", "to"}
    return [token for token in tokens if token not in stop_words]


def _has_episode_signal(text: str, season: int, episode: int) -> bool:
    haystack = text.lower()
    season_forms = [
        rf"season[\s-]*0?{season}\b",
        rf"s0?{season}\b",
    ]
    episode_forms = [
        rf"episode[\s-]*0?{episode}\b",
        rf"ep\.?[\s-]*0?{episode}\b",
        rf"e0?{episode}\b",
    ]
    return any(re.search(pattern, haystack) for pattern in season_forms) and any(
        re.search(pattern, haystack) for pattern in episode_forms
    )


def _matches_recap(post: dict, show: str, season: int, episode: int) -> bool:
    title = _strip_html(post.get("title", {}).get("rendered", ""))
    excerpt = _strip_html(post.get("excerpt", {}).get("rendered", ""))
    link = post.get("link", "") or ""
    searchable = f"{title} {excerpt} {link}".lower()

    show_tokens = _meaningful_tokens(show)
    if show_tokens and not all(token in searchable for token in show_tokens[:3]):
        return False
    return _has_episode_signal(searchable, int(season), int(episode))


def _error_result(error_type: str, message: str) -> dict:
    return {"status": "error", "error_type": error_type, "message": message}


def search_den_of_geek(show: str, season: int, episode: int) -> dict:
    """Search Den of Geek's WordPress REST API for an episode recap.

    Returns {"status": "found", "url": ..., "excerpt": ...},
    {"status": "not_found"}, or {"status": "error", ...} for network/API failures.
    """
    query = f"{show} season {int(season)} episode {int(episode)} review recap"
    params = urllib.parse.urlencode({
        "search": query,
        "per_page": "5",
        "categories": DEN_OF_GEEK_CATEGORY,
    })
    url = f"{DEN_OF_GEEK_API}?{params}"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "film-tracker-recap-fallback/1.0",
        },
    )
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({"http": DEN_OF_GEEK_PROXY, "https": DEN_OF_GEEK_PROXY})
    )

    try:
        with opener.open(request, timeout=20) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return _error_result("http_error", f"HTTP {exc.code}: {exc.reason}")
    except urllib.error.URLError as exc:
        return _error_result("url_error", str(exc.reason))
    except (TimeoutError, socket.timeout) as exc:
        return _error_result("timeout", str(exc))
    except OSError as exc:
        return _error_result("network_error", str(exc))

    try:
        posts = json.loads(raw)
    except json.JSONDecodeError as exc:
        return _error_result("invalid_json", str(exc))

    if not isinstance(posts, list):
        return _error_result("invalid_response", "Expected WordPress posts list")

    for post in posts:
        if not isinstance(post, dict) or not _matches_recap(post, show, int(season), int(episode)):
            continue
        excerpt = _strip_html(post.get("excerpt", {}).get("rendered", ""))
        title = _strip_html(post.get("title", {}).get("rendered", ""))
        return {
            "status": "found",
            "url": post.get("link", ""),
            "excerpt": excerpt or title,
        }

    return {"status": "not_found"}


__all__ = ["search_den_of_geek"]
