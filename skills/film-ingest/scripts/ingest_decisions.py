from __future__ import annotations

from collections.abc import Mapping

VALID_PROMOTION_DECISIONS = {"same_existing", "new_canonical", "needs_review", "ambiguous"}
AUTO_PROMOTE_DECISIONS = {"same_existing", "new_canonical"}
REVIEW_RISK_FLAGS = {
    "season_ambiguity",
    "franchise_ambiguity",
    "short_alias",
    "multi_work_collision",
    "metadata_conflict",
}
CONFIDENCE_THRESHOLD = 0.90
PROMOTION_REQUIRED_FIELDS = {
    "decision",
    "confidence",
    "target_film_id",
    "canonical_title",
    "reason",
    "risk_flags",
    "search_titles",
}
SOURCE_SELECTION_KEYS = ("douban_id", "bangumi_id", "tvmaze_id")


class IngestDecisionError(ValueError):
    pass


def validate_promotion_decision_payload(payload: Mapping[str, object]) -> dict[str, object]:
    actual = set(payload)
    if actual != PROMOTION_REQUIRED_FIELDS:
        missing = sorted(PROMOTION_REQUIRED_FIELDS - actual)
        extra = sorted(actual - PROMOTION_REQUIRED_FIELDS)
        raise IngestDecisionError(f"promotion decision fields mismatch missing={missing} extra={extra}")

    decision = payload["decision"]
    if not isinstance(decision, str) or decision not in VALID_PROMOTION_DECISIONS:
        raise IngestDecisionError("decision is invalid")

    confidence = payload["confidence"]
    if not isinstance(confidence, (int, float)) or isinstance(confidence, bool) or not 0 <= float(confidence) <= 1:
        raise IngestDecisionError("confidence must be a number between 0 and 1")

    target_film_id = payload["target_film_id"]
    if target_film_id is not None and (not isinstance(target_film_id, int) or isinstance(target_film_id, bool) or target_film_id < 1):
        raise IngestDecisionError("target_film_id must be a positive integer or null")

    canonical_title = payload["canonical_title"]
    if not isinstance(canonical_title, str):
        raise IngestDecisionError("canonical_title must be a string")

    reason = payload["reason"]
    if not isinstance(reason, str) or not reason.strip():
        raise IngestDecisionError("reason must be a non-empty string")

    risk_flags = payload["risk_flags"]
    if not isinstance(risk_flags, list) or not all(isinstance(item, str) and item for item in risk_flags):
        raise IngestDecisionError("risk_flags must be a list of non-empty strings")

    raw_search_titles = payload["search_titles"]
    if isinstance(raw_search_titles, str):
        search_titles = [raw_search_titles] if raw_search_titles else []
    elif isinstance(raw_search_titles, list) and all(isinstance(item, str) and item.strip() for item in raw_search_titles):
        search_titles = [item.strip() for item in raw_search_titles if item.strip()]
    else:
        raise IngestDecisionError("search_titles must be a list of non-empty strings")

    return {
        "decision": decision,
        "confidence": float(confidence),
        "target_film_id": target_film_id,
        "canonical_title": canonical_title.strip(),
        "reason": reason.strip(),
        "risk_flags": list(risk_flags),
        "search_titles": search_titles,
    }


def should_auto_promote(decision: Mapping[str, object]) -> bool:
    decision_name = decision.get("decision")
    target_film_id = decision.get("target_film_id")
    target_is_valid = decision_name != "same_existing" or (isinstance(target_film_id, int) and not isinstance(target_film_id, bool))
    return (
        decision_name in AUTO_PROMOTE_DECISIONS
        and target_is_valid
        and isinstance(decision.get("confidence"), (int, float))
        and not isinstance(decision.get("confidence"), bool)
        and float(decision["confidence"]) >= CONFIDENCE_THRESHOLD
        and isinstance(decision.get("canonical_title"), str)
        and bool(str(decision["canonical_title"]).strip())
        and decision.get("risk_flags") == []
    )


def needs_review(decision: Mapping[str, object]) -> bool:
    risk_flags = decision.get("risk_flags")
    if isinstance(risk_flags, list) and any(flag in REVIEW_RISK_FLAGS for flag in risk_flags):
        return True
    return not should_auto_promote(decision)


def validate_source_selection(raw_selection: object) -> dict[str, object]:
    if raw_selection is None:
        return {}
    if isinstance(raw_selection, str):
        value = raw_selection.strip()
        if not value:
            return {}
        return {"douban_id": value}
    if not isinstance(raw_selection, Mapping):
        raise IngestDecisionError("source selection must be null, string, or object")

    allowed = set(SOURCE_SELECTION_KEYS) | {"reason", "risk_flags"}
    actual = set(raw_selection)
    extra = sorted(actual - allowed)
    if extra:
        raise IngestDecisionError(f"source selection has unsupported fields: {extra}")

    normalized: dict[str, object] = {}
    has_selected_id = False
    for key in SOURCE_SELECTION_KEYS:
        value = raw_selection.get(key)
        if value in (None, "", "null"):
            continue
        if not isinstance(value, str) or not value.strip():
            raise IngestDecisionError(f"{key} must be a non-empty string when provided")
        normalized[key] = value.strip()
        has_selected_id = True

    if has_selected_id:
        reason = raw_selection.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise IngestDecisionError("source selection with ids must include non-empty reason")
        normalized["reason"] = reason.strip()
        risk_flags = raw_selection.get("risk_flags")
        if risk_flags is None:
            normalized["risk_flags"] = []
        elif isinstance(risk_flags, list) and all(isinstance(item, str) and item for item in risk_flags):
            normalized["risk_flags"] = list(risk_flags)
        else:
            raise IngestDecisionError("risk_flags must be a list of non-empty strings")
        return normalized

    return {}


def validate_source_selection_mapping(raw_mapping: object) -> dict[str, dict[str, object]]:
    if raw_mapping in (None, {}):
        return {}
    if not isinstance(raw_mapping, Mapping):
        raise IngestDecisionError("source selections payload must be an object keyed by film_id")
    normalized: dict[str, dict[str, object]] = {}
    for key, value in raw_mapping.items():
        film_id = str(key).strip()
        if not film_id:
            raise IngestDecisionError("film_id keys must be non-empty")
        selection = validate_source_selection(value)
        if selection:
            normalized[film_id] = selection
    return normalized
