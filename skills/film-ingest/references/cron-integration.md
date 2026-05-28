# Cron Integration

How to structure a cron job that handles title_candidates → canonical film ingest.

## Preferred Pattern (Agent-Controlled, 5 Steps)

```
Step 1 — Prepare:
  python3 ~/.hermes/scripts/film_ingest.py --action prepare --enrich-limit 10
  If 0 candidates, stop.

Step 2 — Ingest (identity + canonical writes):
  Use the `film-ingest` skill to resolve identity, write canonical rows, and set tracking.
  The skill handles: scope gate, side mapping, title completion, local dedupe, source identity gate.
  Scripts handle: prepare data, validate JSON format, apply writes, and the prepare→decide→apply pipeline.
  The agent owns: which candidate maps to which existing work, whether to create new canonical rows, fuzzy title resolution.

Step 3 — Survey (agent sees all sources raw):
  python3 ~/.hermes/scripts/film_ingest.py --action survey --film-ids <comma-separated>
  Returns raw results from douban/bangumi/tvmaze with zero routing decisions.
  Agent decision tree (Phase 5.5):
    Step 1: Always pick a douban candidate. Branch entries (season 2, OVA) are valid.
    Step 2: Based on douban country, supplement — Japan→bangumi, Western→tvmaze, others→douban alone.
    Step 3: Verify by year, title, language, subject_type. Ignore wrong-country false positives.

Step 4 — Enrich (agent provides source selections):
  Write source_selections JSON (with reason + risk_flags per film, including "branch_entry" when applicable) and run:
  python3 ~/.hermes/scripts/film_ingest.py --action enrich --source-selections /tmp/selections.json
  When source_selections is provided, the script fetches by explicit IDs — no auto-routing.
  Without source_selections, the script falls back to legacy auto-routing (douban-only, no secondary sources).

Step 5 — Cleanup:
  python3 ~/.hermes/scripts/film_candidate_cleanup.py
```

## Key Principle: Scripts Execute, Agent Decides

- **Scripts do**: fetch, group by comparison_key, validate JSON format, write to DB, run cleanup
- **Agent does**: identity resolution, source selection, ambiguity resolution (multiple TVMaze matches, Bangumi vs TVMaze routing)
- **Gate example**: `confirmed_film_match` with `len(rows)==1` is a deterministic mechanical gate — if exactly one film matches by normalized_title, auto-link. If zero or multiple, hand to agent.
- **Source selection example**: survey returns 3 "Friends" entries on TVMaze (US 1994, Korean 2017, Japanese 2017). Agent reads years, matches against douban data, picks ID 431. Script never makes this call.

## Anti-Patterns

- ❌ Pre-run script that injects JSON context — adds opacity; agent can't see or debug the prepare step.
- ❌ Letting `search_all` auto-route secondary sources — `_should_try_tvmaze` and country-based gates silently skip valid sources. The agent must survey and decide.
- ❌ Hardcoding year-matching or source-selection heuristics in Python instead of letting the agent reason about them.
- ❌ Separate cleanup cron job — cleanup should run immediately after ingest completes, not on a delayed schedule. Merge it into the ingest job as the final step.

## Why 5 Steps Instead of 3

The original 3-step pattern said "the skill handles enrichment internally." This was wrong:
- `search_all` applied `_should_try_tvmaze(title, eng)` which required English title or episode hints — Western shows like "老友记" never triggered TVMaze.
- When TVMaze returned multiple matches (e.g. 3 shows named "Friends"), the internal `search()` function returned None because it required exact unique match.
- Both of these are **fuzzy judgment calls** that belong to the agent, not script logic.

The 5-step pattern makes source selection an explicit agent decision with full visibility into raw survey data.

## Cron Timeout Configuration

Cron execution timeout is via `HERMES_CRON_TIMEOUT` env var (seconds, default 600). Set in `~/.hermes/.env`:

```
HERMES_CRON_TIMEOUT=240
```

Gateway restart required. Shorter timeout (240s) prevents stuck ingest jobs from blocking the scheduler. Typical ingest completes in 60-120s per candidate, so 240s provides comfortable headroom.

Script-only jobs use a separate env var: `HERMES_CRON_SCRIPT_TIMEOUT`.
