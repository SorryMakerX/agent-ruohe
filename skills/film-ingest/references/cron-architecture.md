# Film Pipeline Cron Architecture

## Active Cron Jobs (4 total)

| Job ID | Name | Schedule | Skill | Agent? |
|--------|------|----------|-------|--------|
| `243edeffe027` | films-search-health-check | 每周日 00:00 | films-search | yes |
| `f798189b5ace` | film-candidate-auto-ingest | 每天 00:00 | film-ingest | yes |
| `46051b9788e1` | film-taste-ingest | 每天 03:00 | film-ingest | yes |
| `fe661d6b35e3` | film-watching-refresh-reminder | 每天 19:00 | film-memory | yes |

## Candidate Auto-Ingest Flow (f798189b5ace)

Agent-controlled, no pre-run script.

Flow (3 steps):
1. **Check candidates**: agent runs `film_ingest.py --action prepare --enrich-limit 10`. If 0 candidates, stop.
2. **Ingest**: agent invokes `film-ingest` skill. The skill handles the full pipeline: identity resolution, canonical writes, tracking, enrichment. Do NOT manually decompose into decide/apply/enrich.
3. **Cleanup**: `film_candidate_cleanup.py` (deletes promoted/rejected from title_candidates)

## Design Rules

- `film_candidate_cleanup.py` is a **script**, not a standalone cron job.
- **Agent-controlled, not script-injected** — agent runs `--action prepare` itself, no opaque pre-scripts.
- Taste ingest is fully agent-driven: agent reads domain_knowledge → extracts taste tags → searches Douban → ingests via standard pipeline → writes review. See `references/cron-paths.md` and `references/taste-review-format.md`.
