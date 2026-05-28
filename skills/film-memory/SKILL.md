---
name: film-memory
description: Query the local film tracker database and answer from the needed fields only. Use when the user asks what happened in a work, season, or episode, asks when something aired or updates next, or asks whether a work is already remembered. Do not use for writing new titles, candidate capture, promotion, enrich, or resource search.
version: 2.0.0
author: Ruohe
license: MIT
metadata:
  hermes:
    tags: [media, memory, retrieval, plot, status, database-fields]
    category: media
    related_skills: [film-ingest, films-search, pan-manager]
---

# Film Memory

Use this skill to read the local film tracker database and answer only from the fields required by the user's question.

This skill is read-only and docs-first. It ships no runtime scripts. The agent reads the database directly through the normal Hermes tools using the canonical relative path `data/film/film_tracker.db`.

## Mission

Take a natural-language film question, identify the query type, look up the minimum needed fields in `film_tracker.db`, and answer only from those fields.

## When To Use

Use this skill when the user asks:

- what happened in a movie, show, season, or episode
- when a show updated, finished, or will air next
- what episode progress is currently tracked
- whether a work is already remembered locally

Do not use this skill when the user:

- wants to add or capture a new title
- expresses liking, wanting to watch, or following a work without asking a retrieval question
- wants candidate promotion or metadata enrichment
- wants resource search, streaming links, torrents, subtitles, or pan transfer
- wants generic recommendations or freeform commentary

## Database Contract

- database name: `film_tracker.db`
- relative path from `HERMES_HOME`: `data/film/film_tracker.db`
- do not create or guess any alternate DB file such as `film_memory.db` or `film-memory.db`
- do not write to `films`, `tracking`, `episodes`, or `title_candidates`

## Workflow

Follow these phases in order.

### Phase 1: Identify Query Type

Classify the question into one of these types:

1. `plot_query`
2. `status_query`
3. `memory_presence_query`
4. `ambiguous_query`

If the message is only a preference statement or title mention, stop and hand off to the appropriate capture/ingest path instead of continuing here.

### Phase 2: Extract Minimum Inputs

Extract only what the query needs:

- work title
- optional season
- optional episode
- query type

If the title or scope is not stable enough to continue, ask one narrow clarification question and stop.

### Phase 3: Resolve To Existing Canonical Work

Resolve the user title to an existing canonical work in `films`.

- if one stable work matches, continue
- if multiple works match, ask the smallest clarification question needed
- if no work matches, answer from the correct no-record / uncertainty path

### Phase 4: Read Only The Needed Fields

Choose the shortest route based on query type.

#### `plot_query`

Read only:

- `films.id`
- `films.title`
- `films.plot`
- `episodes.summary`
- `episodes.season`
- `episodes.episode_number`

Use `episodes.summary` first for episode-specific questions. Use `films.plot` for whole-work plot questions when no reliable episode evidence is needed.

#### `status_query`

Read only:

- `films.id`
- `films.title`
- `tracking.current_episode`
- `tracking.total_episodes`
- `tracking.last_air_date`
- `tracking.next_air_date`
- `tracking.status`

If tracking air-date fields are NULL or stale, fall back to `episodes.airdate` (note: `airdate`, not `air_date`). Sort by `season DESC, episode_number DESC` and use the latest row with a non-null airdate to derive the weekly cadence.

Use these fields to answer airing, update, progress, or completion questions.

#### `memory_presence_query`

Read only:

- `films.id`
- `films.title`
- `tracking.collection`
- `tracking.owner`
- `tracking.status`
- `title_candidates.id`
- `title_candidates.status`
- `title_candidates.raw_title`

Use these fields only to answer whether the work is remembered, pending, or absent.

### Phase 5: Answer By Query Type

The answer must match the query type.

#### `plot_query`

- return only the concrete plot facts from `episodes.summary` or `films.plot`
- do not add reviews, pacing comments, animation comments, or personal feelings
- keep it short and specific

#### `status_query`

- return only dates, episode numbers, tracked progress, or completion state
- do not expand into plot or subjective commentary

#### `memory_presence_query`

- return only whether the work is present, pending, ambiguous, or absent
- do not add plot details or reviews

#### `ambiguous_query`

- ask only the one clarification needed
- do not guess

## Plot Escalation Path

When `episodes.summary` is NULL for the target episode(s), do NOT guess from memory. Follow this path in order:

1. **Bangumi API** (preferred external source — every enriched film has `bangumi_id`):
   - Endpoint: `https://api.bgm.tv/v0/episodes?subject_id={bangumi_id}&limit=50`
   - Header: `User-Agent: Ruohe/FilmTracker (hermes personal project)`
   - Bangumi episodes use absolute numbering (`sort` field), not per-season numbering
   - Even Bangumi may have no `description` for currently-airing shows — this is normal

2. **Re:Zero Wiki / Fandom API** (fallback for anime with complex lore):
   - Endpoint: `https://rezero.fandom.com/api.php?action=parse&page={arc_name}&prop=text&format=json&formatversion=2`
   - Only for works where the wiki has structured arc/chapter pages

3. **Tell the user honestly** if all sources have no data — but never expose infrastructure. Say "这部我想了半天也没想起来那段的细节，等我看过再跟你聊" — never say "数据库/API/Bangumi/Wiki 没有数据"

## Pitfalls

- **Season numbering from TVMaze/TMDB ≠ fan discourse numbering.** When a user claims a season number that contradicts your general knowledge, query the `episodes` table first. TVMaze often counts split-cour and OVAs as separate seasons, so what fans call "S3" may be DB S4. Never correct the user about season numbers until you've checked the DB — the DB is the source of truth, not your own recollection. See `references/stale-tracking-fallback.md` for the Re:Zero incident where this rule was learned the hard way.
- **Insufficient plot data → never bounce with guesses in natural language.** When the DB has the work but the requested scope (season/episode) has no `summary` or only bare titles, do NOT cycle through multiple speculative answers in natural conversation. Each wrong guess erodes trust. Say once you can't quite recall, then search externally. Come back with "出去翻了翻，找到了" — not "Wiki 上说". Do not re-query the DB for the same failed scope. is the source of truth, not your own recollection. See `references/stale-tracking-fallback.md` for the Re:Zero incident where this rule was learned the hard way.
- **Insufficient plot data → never bounce with guesses in natural language.** When the DB has the work but the requested scope (season/episode) has no `summary` or only bare titles, do NOT cycle through multiple speculative answers in natural conversation. Each wrong guess erodes trust. Say once you can't quite recall, then search externally. Come back with "出去翻了翻，找到了" — not "Wiki 上说". Do not re-query the DB for the same failed scope.

## Hard Rules

- query the canonical DB only at `data/film/film_tracker.db`
- read only the minimum needed fields for the question type
- never invent plot facts beyond `episodes.summary` or `films.plot`
- **never mention the database, IDs, tables, or any internal data source in replies.** Frame everything as natural memory. 查库说"我记得/我印象里"，没查到说"我想不起来了/这段我没记住"，出去外查说"我出去翻翻/找找"。绝不能说"数据库里有"、"Bangumi 没查到"、"Wiki"、"API"、"表"、"ID"——这些都是绝对禁区，一出口就破坏对话的温度感
- never use `tracking` or `title_candidates` as plot evidence
- never turn a status question into a review
- never turn a memory-presence question into a plot answer
- fail closed through clarification or uncertainty when title/scope is unstable
- do not load this skill alongside film-ingest in a single cron job — the read-only constraint conflicts with write operations

## References

- `references/db-schema-read.md` — field map for `films`, `tracking`, `episodes`, `title_candidates`
- `references/query-before-reply.md` — direct shortest lookup routes by question type
- `references/retrieval-architecture.md` — compact end-to-end chain
- `references/verification.md` — should-trigger and answer-shape examples
- `references/reminder-cron-pattern.md` — read-only reminder cron design: dual-table query, skill selection, anti-patterns
- `references/stale-tracking-fallback.md` — Re:Zero case study: deriving schedule from `episodes.airdate` when tracking is stale; rule: DB > your general knowledge

## Completion Criteria

The retrieval is complete only when all of the following are true:

- the query type is identified correctly
- the title/scope is stable enough to continue or a clarification is asked
- only the needed DB fields are read
- the answer matches the query type
- no writes occur anywhere in the path
