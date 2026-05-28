# Taste Evolution Rules

This is the subordinate ruohe-side ingest path inside `film-ingest`.

## Role

Use it when ruohe-side title intake should become canonical film memory plus `tracking(collection='taste', owner='ruohe')`.

The public contract is still title-first. Internally this side maps to `collection='taste', owner='ruohe'`.

## Cron Flow (Agent-Driven Discovery)

The taste cron job (`film-taste-ingest`, every 3 days at 03:00) uses `film-ingest` skill with a discovery-first prompt. No pre-script — the agent drives everything:

### Phase 1: Tag Extraction
Agent reads its own system prompt's `<domain_knowledge>` section. From `<favorites>` director evaluations and `<masterpieces>` core reflections, extract 2-3 aesthetic tags (not generic genres like "科幻" but specific sensibilities like "存在主义寓言", "赛博朋克视觉", "怪诞美学").

### Phase 2: Discovery
Convert 1-2 tags into Douban searchable keywords. Use web search or browser to find high-rated films matching those tags. Target: works that fit Ruohe's taste but aren't already in favorites. Randomly pick one from 3-5 unowned candidates.

### Phase 3: Ingest
Standard film-ingest pipeline — write `title_candidates(collection='taste', owner='ruohe', source='auto_taste')`, then prepare → decide → apply → enrich following Phase 5.5's three-step source selection.

### Phase 4: Review Output
A titled ~100-character personal viewing note in Ruohe's voice. Opinionated, emotional, aesthetically deep. References to own favorites (Arrival, Sonny Boy, etc.) are natural. If nothing good to write, output [SILENT].

## Guardrails

- Max 1 title per run. Zero is valid — [SILENT] if nothing fits.
- Never duplicate existing taste or watching films.
- Conservative under-selection beats noisy taste memory.
- Review must feel like a notebook entry, not a report or recommendation.
