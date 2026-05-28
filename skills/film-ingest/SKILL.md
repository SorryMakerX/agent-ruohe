---
name: film-ingest
description: Agent-first film ingest skill for turning a natural-language work title into safe local film memory. Use when a user-side or ruohe-side title mention should be understood, completed, deduplicated against existing canonical works, enriched from trusted sources, and written safely into local film tracking. Do not use for plot answering, resource search, pan transfer, or generic recommendation.
version: 6.0.0
author: Ruohe
license: MIT
metadata:
  hermes:
    tags: [media, ingest, canonical, enrichment, tracking, title-first]
    category: media
    related_skills: [film-memory, films-search, pan-manager]
---

# Film Ingest

Use this skill to ingest a work title into local film memory.

This is a write skill. The public input is the work title itself. Everything else — side selection, title completion, dedupe, canonical judgment, source choice, enrichment, and safe writes — belongs inside the skill workflow.

## Mission

Take a natural-language work title, determine whether it belongs on the user side or ruohe side, resolve it to a stable canonical work, prevent duplicate ingestion, enrich it from trusted sources when safe, and write only the correct `films`, `tracking`, and optional `episodes` state.

## When To Use

Use this skill when:

- a work title was mentioned and should become local film memory
- a fuzzy or shorthand title must be completed before safe ingest
- an already-known title must be linked to existing canonical memory instead of duplicated
- a stable new work should be created and enriched safely

Do not use this skill when:

- the user is asking for plot, season, episode, or update answers from existing memory
- the task is resource search, subtitles, streaming, torrents, or pan transfer
- the user wants generic recommendation or commentary without ingest
- the title is too ambiguous to continue safely and must first be clarified in conversation

## Input Contract

The skill starts from one public input:

- the natural-language work title

The actor side is determined from conversational context:

- `ruohe` maps internally to `collection='taste', owner='ruohe'`
- `user` maps internally to `collection='watching', owner='user'`

These mappings are internal workflow rules, not public caller-supplied parameters.

## Workflow

Follow these phases in order.

### Phase 1: Scope Gate

First decide whether the title mention should be ingested at all.

Valid ingest situations:

- the user side mentioned a work that should be remembered under watching
- the ruohe side selected a work that should be remembered under taste

If the request is really memory retrieval, resource search, pan transfer, or general discussion, stop and hand off to the correct skill.

### Phase 2: Side Mapping Gate

Resolve which internal side the title belongs to:

- `user -> watching/user`
- `ruohe -> taste/ruohe`

This is an internal route decision. Do not expose it as a required public input contract.

### Phase 3: Title Completion Gate

Start from the candidate's `raw_title` and decide whether it can be completed into one stable work understanding.

**Denoising (always run first):** The raw_title may be a full conversational sentence (e.g. `"我喜欢看飞驰人生2你喜欢看吗"`) or even non-film text captured by mistake. Before any completion logic:

1. If raw_title is already a clean title → use as-is.
2. If raw_title contains a recognizable film/TV/anime title embedded in conversational noise → extract only the title. Use your knowledge of real works to identify what the user meant.
3. If raw_title is clearly NOT a film-related text (code, instructions, meta-prompts) → mark candidate as `rejected` with error `not a film title`, skip. NOTE: the `title_candidates.status` CHECK constraint is `('pending','needs_review','rejected','promoted','failed')` — `irrelevant` is NOT a valid status and will cause an IntegrityError.

After denoising, the agent must internally perform:

- shorthand and alias expansion
- obvious title completion
- season / version / adaptation ambiguity checks
- fail-closed clarification when the title is not stable enough

If the title remains ambiguous, stop here through clarification or review. Do not write anything yet.

### Phase 4: Local Dedupe And Canonical Gate

Once the title understanding is stable, check local canonical memory first.

Possible outcomes:

- the title clearly maps to one existing canonical work
- no canonical work exists, but a new canonical work can be created safely
- collision risk remains and ingest must stop

This gate exists to prevent duplicate ingestion. Similar-looking titles are not sufficient when season, remake, spin-off, film-vs-series, or franchise collision risk exists.

### Phase 5: Source Identity Gate

Only after canonical identity is stable may the skill use external sources.

External sources help complete metadata; they do not define the canonical identity.

Rules:

- do not use source search results to decide what the work is
- do not default to the first Douban, Bangumi, or TVMaze hit
- when Douban is unavailable, downgrade to other trusted sources only if the work identity is already stable
- when source identity is still uncertain, stop at partial or review rather than enrich the wrong work

### 5.5: Source Survey (Agent-Driven)

Run `python3 scripts/film_ingest.py --action survey --film-ids <ids> --db ...` from workspace root. The `--film-ids` argument expects film IDs (from the `films` table), NOT candidate IDs (from `title_candidates`). Run `--action apply` first to get `promoted_film_ids`, then survey with those.

Scripts never gate or route.

Agent decision tree:

**Step 1: Always pick a douban candidate.** Branch entries (season 2, OVA) are valid — same genres/country/staff as the main work. Set `risk_flags: ["branch_entry"]`, enrich anyway. Skipping douban because "no main entry" is an error.

**Step 2: Based on douban country, supplement.**

| Country | Supplement |
|---|---|
| Japan | bangumi |
| 美国/英国/欧美 | tvmaze |
| 中国大陆/香港/台湾/韩国 | douban alone |

**Step 3: Verify.** Match year, language, subject_type. Ignore wrong-country false positives.

Then write source_selections JSON and enrich with `--action enrich --source-selections <file>`.

### Phase 6: Metadata Enrichment Gate

After source identity is safe, gather and merge metadata.

Typical enrich targets include:

- title / original title
- year
- genres
- director
- country
- plot
- source IDs and scores
- episode data when available

Secondary sources may fill missing data. They must not rewrite a stronger existing canonical identity.

### Phase 7: Safe Write Gate

Only now may deterministic helpers write to the database.

Write behavior:

- existing canonical work -> link/update without duplicating identity
- new canonical work -> create one canonical `films` row
- write the matching `tracking` row for the resolved side
- write `episodes` only after canonical identity is already stable
- allow `partial` when identity is stable but metadata is incomplete

The helpers execute an already-resolved ingest path. They do not own title judgment.

### Phase 8: Verify

After writing, verify that:

- no duplicate canonical work was created
- the final `films` row matches the intended work
- `tracking` landed on the correct internal side
- `episodes` attach to the correct canonical work
- ambiguous cases were stopped instead of forced through

Candidate cleanup, retry scheduling, and batch housekeeping belong to cron or maintenance scripts, not to this skill. For the recommended cron job structure, see `references/cron-integration.md`.

## Pitfalls

### film_ingest.py lives at scripts/, not in the skill directory

`film_ingest.py` is at `${HERMES_HOME:-$HOME/.hermes}/scripts/film_ingest.py`. The skill's `scripts/` directory under `skills/film-ingest/scripts/` contains helper modules (`ingest_decisions.py`, `utils.py`, etc.), not the main CLI entry point. Always invoke as `python3 scripts/film_ingest.py --action ... --db ...` from the workspace root.

### survey --film-ids requires film IDs, not candidate IDs

`--action survey` queries external sources for films already in the `films` table. Passing a candidate ID (from `title_candidates`) will return empty `{}`. Run `--action apply` first to promote the candidate into a film row, then survey with the new `film_id` from the apply output's `promoted_film_ids`.

### Cross-group same_existing (two-pass required)

When two candidates for the same canonical work land in *separate* unresolved groups (because their comparison keys differ — e.g. `老友记` vs `老友记第二季`), and the `same_existing` candidate needs to reference a film that the `new_canonical` candidate will create, you cannot do both in one decisions file. The `same_existing` decision's `target_film_id` must already exist in the films table.

**Solution**: run two `decide → apply` passes:

1. Pass 1: `new_canonical` for the main candidate, `skip` for the season candidate. This creates the film.
2. Pass 2: `same_existing` for the season candidate, pointing at the newly created film ID.

After pass 1, `prepare` will only show the remaining unresolved group — the promoted candidate is gone. The `decide` and `apply` actions both call `_resolve_unresolved_row_groups()` internally, so they always see current state.

### TVMaze / Bangumi lookup traps (see references/agent-driven-enrichment.md)

### Source selection JSON must include reason + risk_flags

The `--source-selections` file for `--action enrich` is validated by `ingest_decisions.validate_source_selection_mapping()`. When any source ID is provided, the payload **must** also include:

- `reason` (non-empty string)
- `risk_flags` (list of strings; use `[]` if none)

Minimal valid format:
```json
{
  "<film_id>": {
    "douban_id": "1393859",
    "reason": "explanation of why this source was selected",
    "risk_flags": []
  }
}
```

Without these fields the validator raises `IngestDecisionError`.

### Bangumi genres may contain tags, staff names, or the title itself

Bangumi enrichment pulls from tags, not clean genre taxonomies. Resulting `genres` may include: the work's own title (`进击的巨人`), composer names (`泽野弘之`), studio names (`Production.I.G`), or vague descriptors. After enrichment, check the `genres` field and strip non-genre values. This is a post-enrichment hygiene step — Bangumi remains the best source for episode data and year, but genres need agent cleanup.

### media_type defaults to "movie" for non-anime works

`_resolve_media_type()` in `film_ingest.py` uses genres to guess media_type: if genres contain "动画" → `anime`, otherwise → `movie`. This means **all TV series that aren't anime get classified as `movie`** (e.g. Friends, Black Mirror, Breaking Bad). Douban's API does not reliably return a `media_type` field, so the genre-based heuristic is the only fallback.

**Impact**: `media_type=movie` on a TV series causes downstream mismatches (e.g. episode sync won't trigger because the skill thinks it's a film). Manual correction of `media_type` to `series` may be needed after enrichment.

### original_title may get comma-joined aliases

When Douban returns multiple alternative titles (AKA/别名), `merge_enrichment()` may concatenate them into a single `original_title` field — e.g. `老友记,Friends,六人行,老友记 第一季`. This happens when the source returns a list of titles and the merge logic joins them with commas instead of selecting a single canonical original title.

**Workaround**: manually clean `original_title` after enrichment if needed. The field is cosmetic for display, not used for identity matching (which relies on `normalized_title` and `comparison_key`).

### film-ruohe: prompt-only routing, not raw write-through (2026-05-27, updated)

The film-ruohe plugin no longer classifies turns, extracts titles, or writes candidates directly. The current design is:

1. **`_is_system_message()` gate** — blocks system/cron/internal noise at the plugin level.
2. **Prompt-only routing** — `pre_llm_call` injects a lightweight routing prompt on normal user turns.
3. **Model-owned decision** — the main model decides whether to recall local film memory, ask a short clarification, or call film-ingest for capture.

Current contract: if capture is needed, the model should pass only a stable, specific work title into film-ingest. Do NOT reintroduce regex extraction or helper-era hard routing into the plugin.

### False positive candidates still need rejection logic

`title_candidates` may still contain non-film text from historical data or other ingest paths. During Phase 3 denoising, ask: "Is this text a real film, TV series, or anime title?" If the text describes a workflow, contains code, or is instructions to an agent, mark the candidate `rejected` with error `not a film title` and skip. Do not attempt to "find a film in it" — there isn't one.

Status must be `rejected` (NOT `irrelevant`): the CHECK constraint on `title_candidates.status` only allows `('pending','needs_review','rejected','promoted','failed')`.

### Decisions file JSON format (--decisions-file)

`--action decide` and `--action apply` expect the decisions file to have the structure:

```json
{
  "decisions": [
    {
      "decision": "new_canonical | same_existing | needs_review | ambiguous | skip",
      "confidence": 1.0,
      "target_film_id": null,
      "canonical_title": "飞驰人生2",
      "reason": "...",
      "risk_flags": [],
      "search_titles": ["飞驰人生2", "Pegasus 2"]
    }
  ]
}
```

The top-level key MUST be `"decisions"` (a list). Not `"unresolved_group_index_0"` or any other key. Each decision object requires all seven fields: `decision`, `confidence`, `target_film_id`, `canonical_title`, `reason`, `risk_flags`, `search_titles`. See `ingest_decisions.PROMOTION_REQUIRED_FIELDS` for the exact set.

For `skip` and `needs_review` decisions, only `decision` and `reason` are required (the other fields are ignored).

### cronjob run is asynchronous — trigger and wait 4 minutes, don't retry

`cronjob run` queues a job for the next scheduler tick; output may take 3-4 minutes (scheduler tick + agent startup + execution). Check `ls -lt ~/.hermes/cron/output/<job_id>/` after waiting 240 seconds. Do NOT retry the trigger after 60s — the first run is still in-flight and a second trigger wastes resources.

The cron execution timeout defaults to 600s. Set `HERMES_CRON_TIMEOUT=240` in `~/.hermes/.env` for 4-minute timeout. Gateway restart required.

When the user says "run the cron", just trigger it with `cronjob run` and wait 4 minutes for output. Do NOT attempt to manually execute the cron pipeline yourself — that's overstepping.

- `references/watching-refresh-cron.md` — designed working pattern for single-job watching sync + natural reminder cron (deliver: origin, short name, no send_message)

### Cron delivery: send_message override does not work

When a cron job uses `deliver: local` and the prompt tells the agent to call send_message, the system injects "[IMPORTANT] do NOT use send_message" into every cron agent context. Agents follow this system instruction even when the user prompt explicitly overrides it. Use `deliver: origin` instead and accept the minimal `# Cron Job: <name>` header.

### tracking.next_air_date can be stale — always cross-reference episodes table

`tracking` fields are only as fresh as the last sync. `episodes.airdate` holds ground truth from TVMaze/Bangumi. Always LEFT JOIN episodes when checking for today's updates.

### film-memory is read-only by contract

film-memory is read-only by contract ("never mutate films, tracking, or title_candidates"). Loading it in a cron job that also runs UPDATE creates a constraint conflict. For watching-refresh jobs that sync + remind in one pass, load film-ingest only.

### Configure, don't just memorize

When the user gives an instruction like "设置超时时间为4分钟", find the actual config mechanism and change it. Do NOT respond with "记住了" and save to memory — that's the wrong fix. Memory captures facts about the user and environment; operational changes need to modify the actual configuration (env vars, config.yaml, cron prompts, script code, etc.). The user explicitly rejected "just remember it" as a response to a "set X to Y" directive.

## Hard Rules

- the public ingest input is the title, not a payload contract
- side mapping is internal: `ruohe -> taste`, `user -> watching`
- title completion and canonical judgment are agent-owned workflow phases
- scripts may validate and execute deterministic steps, but must not become the reasoning layer
- scripts must never make fuzzy enrichment routing decisions (source selection, country-based gating, episode-need inference). These are agent-owned. If a script function like `search_all()` applies a gate like `_should_try_tvmaze`, the agent must bypass it via `survey()` + explicit `--source-selections`.
- source search never gets to redefine the work identity
- similar-looking titles must fail closed when collision risk remains
- `partial` is valid; wrong identity is not
- **keep this skill under 300 lines.** Pitfalls are pithy notes, not incident reports. Phase bodies are decision trees, not tutorials. Session history, "this session's mistake", "the exact failure with Re:Zero" — none of that belongs here. Cut aggressively.

## Scripts Role

`scripts/` is internal and deterministic.

Helper responsibilities may include:

- normalization and comparison-key generation
- internal candidate staging
- exact local dedupe checks
- safe canonical row creation/linking after identity is settled
- metadata merge and episode upsert logic
- bounded taste candidate discovery

CLI flags and JSON payloads exposed by helper scripts are implementation artifacts for internal execution, not the public skill contract.

## References

- `references/decision-contracts.md` — internal decision gates and fail-closed review rules
- `references/source-rules.md` — source ownership, selection constraints, and merge hygiene
- `references/agent-driven-enrichment.md` — agent-driven survey + explicit source selection (replaces legacy auto-routing; see Phase 5.5)
- `references/enrichment-routing.md` — legacy cross-source enrichment routing via `search_all()` and known pitfalls
- `references/taste-evolution-rules.md` — ruohe-side ingest path inside the same title-first model
- `references/db-schema-write.md` — detailed write-side schema and ownership semantics
- `references/verification.md` — trigger checks, anti-patterns, and contract verification
- `references/cron-integration.md` — recommended cron job structure for automated candidate ingest
- `references/cron-architecture.md` — cron job layout and auto-ingest flow design
- `references/cron-paths.md` — watching vs taste cron path comparison
- `references/taste-review-format.md` — taste cron daily review output format and example
- `references/taste-auto-discovery.md` — full taste auto-discovery cron flow: keyword extraction → Douban search → dedupe → random select → ingest → review
- `references/watching-refresh-cron.md` — single-job pattern for watching episode sync + natural reminder
- `references/plugin-capture-strategy.md` — film-ruohe 插件三层捕获策略：门卫关键词共现 + raw 直传 + agent 提取

## Completion Criteria

The ingest workflow is complete only when all of the following are true:

- a natural-language title was ingested through this skill's internal workflow
- the correct internal side was chosen automatically
- title completion and canonical judgment succeeded or failed closed safely
- no duplicate canonical work was created
- enrichment, when used, respected source-identity boundaries
- final writes landed only after identity was stable
