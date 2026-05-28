# Internal Decision Gates

This reference describes the internal decision checkpoints inside `film-ingest`.

These are workflow gates, not public caller inputs.

## 1. Title Completion Gate

Starting from the raw work title, the agent must decide whether it can complete the title to one stable work understanding.

Good continuation signals:

- one obvious shorthand expansion
- one dominant alias resolution
- season / version context that removes ambiguity
- one stable interpretation after checking local memory

Stop signals:

- multiple plausible works remain
- same-series season / film / spin-off ambiguity remains
- remake / reboot / adaptation collision remains
- the title is too short or overloaded to bind safely

If a stop signal remains, the result is review or clarification, not write-through.

## 2. Canonical Gate

After title completion, decide whether the work:

- maps to one existing canonical film
- can safely become one new canonical film
- must stop because the local dedupe picture is still unstable

This gate exists to prevent duplicate canonical rows.

## 3. Review Semantics

Use review or clarification when:

- more than one work remains plausible
- local matches are similar but not safely identical
- season / franchise / adaptation collision remains
- source search would be needed to guess identity rather than confirm it
- there is not enough confidence to justify a write

`skip` is an internal no-write outcome for a pass. It is not the public skill contract.

## 4. Internal Helper Artifacts

Deterministic helpers may still validate internal artifacts such as:

- promotion decisions
- source-selection choices
- risk flags
- canonical row targets

Those artifacts exist to execute an already-settled workflow path. They are not the reasoning source and must not be presented as the skill's public input model.

Current deterministic validation lives in `scripts/ingest_decisions.py`.

## 5. Common Risk Flags

Examples of blocking risk that should keep ingest from auto-write:

- `season_ambiguity`
- `franchise_ambiguity`
- `short_alias`
- `multi_work_collision`
- `metadata_conflict`

Non-empty blocking risk means the safe default is review, not optimism.
