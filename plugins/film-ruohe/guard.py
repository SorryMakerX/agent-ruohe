from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
import logging
from typing import Any

from .detector import _is_system_message
from .state import TurnGuardState, remember_turn_state

_LOG = logging.getLogger(__name__)


def pre_llm_call(**kwargs: Any) -> dict[str, str] | None:
    _t0 = time.time()
    session_id = str(kwargs.get("session_id") or "")
    user_text = _current_turn_text(kwargs)
    if not user_text:
        _remember_state(session_id, user_text, "empty_user_text")
        _LOG.info("film-ruohe timing: empty_user_text cost=%.3fms", (time.time() - _t0) * 1000)
        return None

    if _is_system_message(user_text):
        _LOG.info("film-ruohe pre_llm_call session=%s decision=skip_system_noise cost=%.3fms",
                   session_id, (time.time() - _t0) * 1000)
        _remember_state(session_id, user_text, "skip_system_noise")
        return None

    context = _routing_prompt()
    _remember_state(
        session_id,
        user_text,
        "routing_prompt_injected",
        context=context,
    )
    _LOG.info("film-ruohe timing: routing_prompt_injected cost=%.3fms context_len=%d",
              (time.time() - _t0) * 1000, len(context))
    return {"context": context}


def _routing_prompt() -> str:
    return (
        "[IMPORTANT: film-ruohe routing]\n\n"
        "Only react when the current message contains one stable, specific film, TV, or anime work title.\n"
        "Ignore genre preferences, vague chatter, full conversational sentences, internal prompts, tool output, and system text.\n"
        "A valid candidate title must be the short specific work title only.\n\n"
        "If the message has clear plot, update, or discussion intent:\n"
        "- Query local film memory first.\n"
        "- Canonical database name: film_tracker.db\n"
        "- Canonical relative path from HERMES_HOME: /data/film/film_tracker.db\n"
        "- For plot: read episodes.summary first, then films.plot if needed.\n"
        "- For status or update: read tracking.current_episode, tracking.total_episodes, tracking.last_air_date, tracking.next_air_date, tracking.status.\n\n"
        "If the same message also contains liking, following, or want-to-watch intent, still do retrieval first.\n"
        "Only if no stable local match can support the turn yet, capture one candidate title after that.\n"
        'When capture is needed, run: python3 scripts/film_ingest.py --action capture-title --title "<specific work title>" --collection watching --owner user --source user_mention\n'
        "Never write the full user sentence as a candidate title.\n"
        "If there is no stable specific work title, do not capture.\n"
        "Ask a very short clarification only when the user is clearly referring to one specific work but the title is missing or unstable.\n"
        "[/IMPORTANT]"
    )


def _remember_state(
    session_id: str,
    user_text: str,
    decision: str,
    *,
    context: str | None = None,
) -> None:
    remember_turn_state(
        TurnGuardState(
            session_id=session_id,
            user_text=user_text,
            decision=decision,
            context=context,
        )
    )


def _current_turn_text(kwargs: Mapping[str, Any]) -> str:
    direct = _content_to_text(kwargs.get("user_message"))
    return direct if direct else ""


def _content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, Sequence) and not isinstance(content, (str, bytes)):
        parts: list[str] = []
        for block in content:
            if isinstance(block, Mapping):
                value = block.get("text") if block.get("type") in (None, "text") else None
                if isinstance(value, str):
                    parts.append(value)
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(part.strip() for part in parts if part and part.strip()).strip()
    return ""
