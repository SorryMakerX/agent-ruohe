from __future__ import annotations

from collections.abc import Mapping

VALID_DECISIONS = {"accept", "reject", "needs_review"}
MAX_ACCEPT = 2


class TasteDecisionError(ValueError):
    pass


def validate_decision_payload(payload: Mapping[str, object]) -> dict[str, object]:
    required = {"douban_id", "decision", "reason"}
    actual = set(payload)
    missing = sorted(required - actual)
    if missing:
        raise TasteDecisionError(f"missing decision fields: {missing}")

    douban_id = payload.get("douban_id")
    if not isinstance(douban_id, str) or not douban_id.strip():
        raise TasteDecisionError("douban_id must be a non-empty string")

    decision = payload.get("decision")
    if not isinstance(decision, str) or decision not in VALID_DECISIONS:
        raise TasteDecisionError("decision must be accept/reject/needs_review")

    reason = payload.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise TasteDecisionError("reason must be a non-empty string")

    return {
        "douban_id": douban_id.strip(),
        "decision": decision,
        "reason": reason.strip(),
    }


def validate_decisions_payload(raw_payload: object) -> dict[str, object]:
    if not isinstance(raw_payload, Mapping):
        raise TasteDecisionError("payload must be an object")

    schema = raw_payload.get("schema")
    if schema != "film_taste_decisions.v1":
        raise TasteDecisionError(f"invalid schema: {schema}")

    candidates = raw_payload.get("candidates")
    if not isinstance(candidates, list):
        raise TasteDecisionError("candidates must be a list")

    decisions = raw_payload.get("decisions")
    if not isinstance(decisions, list):
        raise TasteDecisionError("decisions must be a list")

    normalized = [validate_decision_payload(item) if isinstance(item, Mapping) else (_ for _ in ()).throw(TasteDecisionError("each decision must be an object")) for item in decisions]

    accept_count = sum(1 for item in normalized if item["decision"] == "accept")
    if accept_count > MAX_ACCEPT:
        raise TasteDecisionError(f"too many accept decisions: {accept_count} > {MAX_ACCEPT}")

    return {
        "schema": schema,
        "candidates": candidates,
        "decisions": normalized,
    }
