#!/usr/bin/env python3
"""Cron-only semantic dedupe guardrails for title candidates."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Any
from ingest_decisions import (
    AUTO_PROMOTE_DECISIONS,
    CONFIDENCE_THRESHOLD,
    PROMOTION_REQUIRED_FIELDS,
    REVIEW_RISK_FLAGS,
    VALID_PROMOTION_DECISIONS,
    needs_review,
    should_auto_promote,
    validate_promotion_decision_payload,
)

DEDUPE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": True,
    "properties": {
        "decision": {"type": "string", "enum": sorted(VALID_PROMOTION_DECISIONS)},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "target_film_id": {"type": ["integer", "null"], "minimum": 1},
        "canonical_title": {"type": "string"},
        "reason": {"type": "string"},
        "risk_flags": {"type": "array", "items": {"type": "string"}},
        "search_titles": {"type": "array", "items": {"type": "string"}},
    },
    "required": sorted(PROMOTION_REQUIRED_FIELDS),
}


class DedupeValidationError(ValueError):
    """Raised when a structured dedupe payload is missing or malformed."""


def decision_instructions() -> str:
    return (
        "You are an ingest semantic dedupe checker. Return only strict JSON matching the schema. "
        "Decide whether all candidate title observations refer to the same existing canonical film, one new canonical film, "
        "or whether human review is required. Never guess through season, franchise, short-alias, multi-work, or metadata conflicts. "
        "Any non-empty risk_flags blocks auto-promotion; use needs_review or ambiguous for season/franchise uncertainty. "
        "Use decision=same_existing only when target_film_id is one of the supplied existing films. "
        "Use decision=new_canonical only when every candidate clearly names the same screen work and no existing film matches, with no plausible season/franchise ambiguity. "
        "For ambiguity, use decision=needs_review or decision=ambiguous, lower confidence when appropriate, and include risk_flags."
    )


def build_dedupe_input(candidates: Sequence[Mapping[str, Any]], existing_films: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    candidate_payload = [
        {
            "id": int(candidate["id"]),
            "raw_title": str(candidate["raw_title"]),
            "normalized_title": str(candidate["normalized_title"]),
            "comparison_key": str(candidate["comparison_key"]),
            "collection": str(candidate["collection"]),
            "owner": str(candidate["owner"]),
            "source": str(candidate["source"]),
            "last_context": candidate["last_context"] or "",
        }
        for candidate in candidates
    ]
    film_payload = [
        {
            "id": int(film["id"]),
            "title": film["title"] or "",
            "normalized_title": film["normalized_title"] or "",
            "original_title": film["original_title"] or "",
            "year": film["year"] if "year" in film.keys() else None,
            "metadata_status": film["metadata_status"] or "",
            "media_type": film["media_type"] if "media_type" in film.keys() else "",
        }
        for film in existing_films
    ]
    return [
        {
            "type": "text",
            "text": json.dumps(
                {"candidates": candidate_payload, "existing_films": film_payload},
                ensure_ascii=False,
                sort_keys=True,
            ),
        }
    ]


def request_dedupe_decision(
    client: Any,
    candidates: Sequence[Mapping[str, Any]],
    existing_films: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    if client is None or not hasattr(client, "complete_structured"):
        raise DedupeValidationError("dedupe requires injected client.complete_structured")
    result = client.complete_structured(
        instructions=decision_instructions(),
        input=build_dedupe_input(candidates, existing_films),
        json_schema=DEDUPE_SCHEMA,
        schema_name="film_tracker.candidate_semantic_dedupe",
        purpose="film-tracker.candidate-semantic-dedupe",
        temperature=0.0,
        max_tokens=256,
    )
    parsed = getattr(result, "parsed", None)
    if not isinstance(parsed, Mapping):
        raise DedupeValidationError("structured dedupe returned no validated JSON object")
    return validate_decision_payload(parsed)


def validate_decision_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    try:
        return validate_promotion_decision_payload(payload)
    except Exception as exc:
        raise DedupeValidationError(str(exc)) from exc


def serialize_decision(decision: Mapping[str, Any]) -> str:
    return json.dumps(dict(decision), ensure_ascii=False, sort_keys=True)
