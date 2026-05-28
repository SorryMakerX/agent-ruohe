from __future__ import annotations

from collections import OrderedDict
from dataclasses import asdict, dataclass, field
from time import time
from typing import Any

MAX_TURN_STATES = 128
STATE_TTL_SECONDS = 60 * 60 * 6
DEFAULT_SESSION_KEY = "__default__"


@dataclass(slots=True)
class TurnGuardState:
    session_id: str
    user_text: str
    decision: str
    context: str | None = None
    created_at: float = field(default_factory=time)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_turn_states: OrderedDict[str, TurnGuardState] = OrderedDict()


def session_key(session_id: str | None) -> str:
    clean = str(session_id or "").strip()
    return clean or DEFAULT_SESSION_KEY


def remember_turn_state(state: TurnGuardState) -> None:
    _cleanup_expired()
    key = session_key(state.session_id)
    _turn_states[key] = state
    _turn_states.move_to_end(key)
    while len(_turn_states) > MAX_TURN_STATES:
        _turn_states.popitem(last=False)


def get_turn_state(session_id: str | None) -> TurnGuardState | None:
    _cleanup_expired()
    key = session_key(session_id)
    state = _turn_states.get(key)
    if state is not None:
        _turn_states.move_to_end(key)
    return state


def clear_turn_state(session_id: str | None) -> None:
    _turn_states.pop(session_key(session_id), None)


def pop_turn_state(session_id: str | None) -> TurnGuardState | None:
    _cleanup_expired()
    return _turn_states.pop(session_key(session_id), None)


def snapshot_turn_states() -> dict[str, dict[str, Any]]:
    _cleanup_expired()
    return {key: value.to_dict() for key, value in _turn_states.items()}


def _cleanup_expired(now: float | None = None) -> None:
    cutoff = (time() if now is None else now) - STATE_TTL_SECONDS
    expired = [key for key, value in _turn_states.items() if value.created_at < cutoff]
    for key in expired:
        _turn_states.pop(key, None)
