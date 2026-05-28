# Cron Ingest Paths

Two cron jobs handle ingest. Both use `film-ingest` skill but with different prompts.

## Watching (`film-candidate-auto-ingest`)

- Schedule: daily 00:00
- Prompt: "Follow the skill's workflow from Phase 1 through Phase 8"
- Flow: prepare → survey (three-source) → agent decides source_selections → enrich → cleanup
- Source selection: Phase 5.5 decision tree (Step 1: always pick douban, even branch entries; Step 2: country-based supplement; Step 3: verify match)
- Candidates source: user mentions via plugin `film-ruohe` → `title_candidates(collection='watching', owner='user')`

## Taste (`film-taste-ingest`)

- Schedule: daily 03:00
- No pre-script — fully agent-driven
- Flow:
  1. Agent reads own `<domain_knowledge>` from system prompt, extracts 2-3 aesthetic tags (e.g. "存在主义寓言", "赛博朋克视觉")
  2. Converts tags to Douban search keywords, searches via web_search/browser
  3. Finds 3-5 candidates, dedupes against local DB, randomly picks one
  4. Ingests via standard pipeline: `title_candidates(collection='taste', owner='ruohe', source='auto_taste')` → prepare → decide → apply → enrich (with Phase 5.5 survey)
  5. Outputs review in unified format (see `references/taste-review-format.md`)
- Source selection: follows Phase 5.5 — douban first, then country-based supplement (Japan → bangumi, Western → tvmaze)
- Output: [SILENT] if no suitable film found

## Key Difference

Watching ingests what users mention; taste discovers what fits 若荷's aesthetic identity. Both now use the same Phase 5.5 source selection logic, eliminating the legacy douban-only discrepancy.
