# Canonical Resolution

`film-memory` must complete fuzzy or shorthand user titles to an **existing canonical work** before plot retrieval.

## Goal

Map a raw user mention such as a shorthand, alias, or incomplete title to one canonical work already stored in local film data.

The semantic completion step belongs to the agent. The helper layer remains read-only and deterministic.

## Agent responsibilities

- inspect existing canonical records and known title mappings
- reuse existing resolution logic or confidence signals
- prefer already-proven canonical mappings when confidence is stable
- return ambiguity instead of forcing a match

## Helper responsibilities

- validate or retrieve against an already completed canonical title
- support deterministic alias/original-title matching where the mapping is explicit in existing records
- return `resolved`, `ambiguous`, or `not_found` without side effects

## Forbidden behavior

- creating a new canonical work
- promoting a candidate
- mutating `films`, `tracking`, or `title_candidates`
- treating “closest-looking title” as good enough when collision risk exists

## Completion order

1. Start from the raw user title mention.
2. Use user wording, season/episode hints, and known memory context to infer the intended work.
3. Map that intention to an existing canonical work.
4. If one canonical work is clearly stable, proceed.
5. If multiple works remain plausible, return ambiguity and clarify.

Only after that should deterministic helper retrieval run.

## Ambiguity classes

Treat all of these as fail-closed cases unless one stable canonical work is clearly established:

- short alias collision
- season ambiguity
- franchise ambiguity
- remake or year ambiguity
- movie vs series ambiguity
- anime vs live-action ambiguity
- multi-work same-title collision

## Clarification behavior

Ask the smallest question needed to continue safely.

Good clarifications:

- “你说的是哪一季的第 2 集？”
- “你说的是哪一版《XXX》？”
- “你说的是电影版还是剧版？”

Bad clarifications:

- exposing database or candidate terminology
- asking multiple unrelated questions at once
- pretending the system already knows the correct work when it does not

## Relationship to adjacent skills

- `film-memory` completes only to existing canonical works.
- `film-ingest` owns capture, promotion, and enrichment.
- `film-memory` may reuse the same safety principles as ingest, but it must stay read-only.
