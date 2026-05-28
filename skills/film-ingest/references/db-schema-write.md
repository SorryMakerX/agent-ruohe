# DB Schema v8

> Active contract for the film tracker v8 split. The fixed schema decisions in `.omo/plans/film-tracker-redesign.md` and `.omo/plans/title-candidate-staging.md` are authoritative over older architecture notes.

## Scope

v8 separates work metadata, relationship/progress state, episode facts, and raw title observations:

- `films` stores promoted canonical works only, with static metadata, source IDs, scores, plot text, and enrichment state.
- `tracking` stores relationship and progress state for a canonical work.
- `episodes` stores per-episode metadata and summaries for a canonical work.
- `title_candidates` stores unconfirmed runtime title mentions before promotion.

This contract defines the target schema, enum meaning, title normalization rule, precedence rules, evidence semantics, candidate lifecycle, and legacy field map that migration work must follow.

## Schema

```sql
CREATE TABLE IF NOT EXISTS films (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    normalized_title TEXT NOT NULL,
    original_title TEXT,
    year INTEGER,
    country TEXT DEFAULT '',
    genres TEXT,
    director TEXT,
    plot TEXT,
    media_type TEXT DEFAULT 'unknown',
    douban_id TEXT,
    tvmaze_id INTEGER,
    bangumi_id TEXT,
    douban_score REAL,
    bangumi_score REAL,
    douban_snippets TEXT,
    metadata_status TEXT NOT NULL DEFAULT 'title_only',
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_films_douban_id ON films(douban_id) WHERE douban_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS idx_films_tvmaze_id ON films(tvmaze_id) WHERE tvmaze_id IS NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS idx_films_bangumi_id ON films(bangumi_id) WHERE bangumi_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_films_normalized_title ON films(normalized_title);

CREATE TABLE IF NOT EXISTS tracking (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    film_id INTEGER NOT NULL REFERENCES films(id) ON DELETE CASCADE,
    collection TEXT NOT NULL CHECK(collection IN ('taste','watching')),
    owner TEXT NOT NULL DEFAULT 'user' CHECK(owner IN ('ruohe','user')),
    status TEXT NOT NULL DEFAULT 'tracking' CHECK(status IN ('tracking','watched')),
    current_episode INTEGER DEFAULT 0,
    total_episodes INTEGER DEFAULT 0,
    notified_episode INTEGER DEFAULT 0,
    last_air_date TEXT,
    next_air_date TEXT,
    source TEXT NOT NULL DEFAULT 'manual' CHECK(source IN ('seed','user_mention','manual','douban','bangumi','tvmaze','auto_taste')),
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now')),
    UNIQUE(film_id, collection, owner)
);
CREATE INDEX IF NOT EXISTS idx_tracking_collection_owner ON tracking(collection, owner);
CREATE INDEX IF NOT EXISTS idx_tracking_status ON tracking(status);

CREATE TABLE IF NOT EXISTS episodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    film_id INTEGER NOT NULL REFERENCES films(id) ON DELETE CASCADE,
    season INTEGER DEFAULT 1,
    episode_number INTEGER NOT NULL,
    title TEXT,
    summary TEXT,
    airdate TEXT,
    source TEXT DEFAULT 'unknown',
    language TEXT DEFAULT 'unknown',
    UNIQUE(film_id, season, episode_number)
);
CREATE INDEX IF NOT EXISTS idx_episodes_film ON episodes(film_id);

CREATE TABLE IF NOT EXISTS title_candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    raw_title TEXT NOT NULL,
    normalized_title TEXT NOT NULL,
    comparison_key TEXT NOT NULL,
    collection TEXT NOT NULL DEFAULT 'watching' CHECK(collection IN ('taste','watching')),
    owner TEXT NOT NULL DEFAULT 'user' CHECK(owner IN ('ruohe','user')),
    source TEXT NOT NULL DEFAULT 'user_mention',
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','needs_review','rejected','promoted','failed')),
    mention_count INTEGER NOT NULL DEFAULT 1,
    first_seen_at TEXT DEFAULT (datetime('now')),
    last_seen_at TEXT DEFAULT (datetime('now')),
    last_context TEXT,
    proposed_film_id INTEGER REFERENCES films(id) ON DELETE SET NULL,
    promoted_film_id INTEGER REFERENCES films(id) ON DELETE SET NULL,
    promotion_reason TEXT,
    llm_decision_json TEXT,
    error TEXT,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_title_candidates_identity ON title_candidates(normalized_title, collection, owner);
CREATE INDEX IF NOT EXISTS idx_title_candidates_comparison_key ON title_candidates(comparison_key);
CREATE INDEX IF NOT EXISTS idx_title_candidates_status_updated ON title_candidates(status, updated_at);
CREATE INDEX IF NOT EXISTS idx_title_candidates_promoted_film ON title_candidates(promoted_film_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_title_candidates_active_unique
    ON title_candidates(comparison_key, collection, owner, source)
    WHERE status IN ('pending','failed','needs_review');
```

## Column Ownership

| Table | Responsibility | Notes |
|-------|----------------|-------|
| `films` | Canonical work identity, metadata, source IDs, scores, snippets, and verified plot storage | No collection or progress state lives here in v8 reads. Runtime unknown mentions must not create canonical film rows. |
| `tracking` | Relationship, ownership, source of relationship, and progress state for canonical films | This table is memory and status state only. It never proves plot facts. |
| `episodes` | Episode identity and local summary text for canonical films | Reliable `summary` values may be factual plot evidence. |
| `title_candidates` | Raw unconfirmed title observations and promotion audit state | Candidate rows are not films, not tracking rows, and not plot evidence. |

### Tracking Field Ownership

`tracking` currently carries three semantic groups:

| Group | Fields | Meaning | Ownership rule |
|-------|--------|---------|----------------|
| Relationship state | `collection`, `owner`, `status`, `source` | Why this row exists and whose relationship it represents | Promotion / seed / manual flows may create or change these fields. Episode sync must not rewrite them. |
| Progress cache | `current_episode`, `total_episodes`, `last_air_date`, `next_air_date` | Cached follow-progress facts derived from known episode data or source sync | Sync flows may refresh these fields. They are not canonical plot evidence and must not be treated as source-of-truth identity metadata. |
| Notification checkpoint | `notified_episode` | Last episode number already consumed by reminder/notification logic | Notification flows may change this field. Episode sync must not rewrite it. |

`tracking.source` means the origin of the relationship row itself, not the authoritative source of `films` metadata or `episodes` facts.

## Enums

### `films.metadata_status`

| Value | Meaning |
|-------|---------|
| `partial` | A source ID, score, country, genre, director, non-reliable plot, or non-reliable episode metadata exists, but no reliable `films.plot` or reliable `episodes.summary` exists. |
| `enriched` | Reliable `films.plot` or reliable `episodes.summary` exists. |
| `title_only` | Deprecated legacy marker retained for schema compatibility and migration. New runtime unknown-title code must not create it. Promotion code should create canonical rows as `partial` or `enriched`; migration may read or remove old title-only rows only when safety predicates pass. |

### `title_candidates.status`

| Value | Meaning |
|-------|---------|
| `pending` | Runtime captured the mention and the title is still awaiting ingest judgment. |
| `needs_review` | Deterministic and LLM checks found ambiguity or insufficient confidence. No film or tracking row is created from this state. |
| `rejected` | The observation should not become a canonical film. |
| `promoted` | Cron linked or created a canonical `films` row and recorded `promoted_film_id`. |
| `failed` | Processing failed with bounded retry metadata. Runtime recapture may reset to `pending` only while `attempt_count < 3`. |

### `tracking.collection`

| Value | Meaning |
|-------|---------|
| `taste` | Ruohe identity or preloaded interest data. |
| `watching` | User interest, following, progress, or promoted mention data. |

### `tracking.owner`

| Value | Meaning |
|-------|---------|
| `ruohe` | Allowed only with `collection='taste'`. |
| `user` | Allowed only with `collection='watching'`. |

Migration must report any legacy anomaly instead of guessing when the collection and owner pairing cannot be derived.

### `tracking.status`

| Value | Meaning |
|-------|---------|
| `tracking` | Active relationship row for a canonical film. Runtime candidate capture alone does not create this row. |
| `watched` | Completed or already watched. |

### `tracking.source`

| Value | Meaning |
|-------|---------|
| `seed` | Relationship row originated from seeded Ruohe taste data. |
| `user_mention` | Relationship row originated from a confirmed user mention. |
| `manual` | Relationship row was added manually. |
| `douban` | Relationship row was created from a Douban-driven add flow. |
| `bangumi` | Relationship row was created from a Bangumi-driven add flow. |
| `tvmaze` | Relationship row was created from a TVMaze-driven add flow. |
| `auto_taste` | Relationship row was created by the taste ingest path from Douban hot list. |

## Normalization Rule

`normalized_title = lower(trim(title))` with ASCII whitespace collapsed to one space and Chinese punctuation `《》「」『』“”‘’` removed from both ends only.

v8 does not transliterate, fuzzy match, or remove punctuation from the middle of the title. Candidate promotion may also compute `comparison_key` for deterministic grouping, but that key does not replace the stored normalized title.

## Evidence Semantics

Only these local fields can support factual plot claims:

- Reliable `films.plot`.
- Reliable `episodes.summary`.

The same `is_reliable_summary()` quality rule applies to both `films.plot` and `episodes.summary`. There is no separate plot quality rule.

These fields and states are not factual plot evidence:

- `films.title`.
- `films.normalized_title`.
- Legacy `films.metadata_status='title_only'` rows.
- `title_candidates` rows in any status.
- Candidate helper statuses `candidate_captured` and `candidate_pending`.
- `tracking.collection`.
- `tracking.owner`.
- `tracking.status`.
- `tracking.current_episode`, `tracking.total_episodes`, and related progress fields.
- `douban_snippets`, scores, IDs, country, genre, director, and other metadata unless later helper contracts explicitly use them for non-plot answers.

Pending candidates are only memory that a title was mentioned. They do not mean the system knows the plot, characters, episode events, ending, quality, exact work identity, or source metadata.

## Taste, Watching, and Precedence

A single canonical `films` row may have both of these relationship rows at the same time:

- `tracking.collection='taste'` with `tracking.owner='ruohe'`.
- `tracking.collection='watching'` with `tracking.owner='user'`.

`taste/ruohe` and `watching/user` can coexist for one film. `taste` wins for Ruohe identity phrasing, such as whether Ruohe knows, likes, or is familiar with a work. `watching` wins for user-progress phrasing, such as whether the user is following a work or what episode progress is tracked.

For generic plot questions, plot evidence only comes from `films.plot` and reliable `episodes.summary`. Plot evidence never comes from `tracking` or `title_candidates`.

All v8 reads must prefer `tracking` for collection, owner, status, episode progress, and air-date state. Generic tracking readers remain canonical-film-only and must not list pending candidates unless a helper-specific pending view is explicitly requested.

## Unknown Title Capture

Unknown or not-yet-confirmed titles may be captured in `title_candidates`, not in `films` and not in `tracking`.

When `ensure_mentioned()` captures an unknown title, it must create or update one active candidate with:

- `raw_title` and `normalized_title` from the mention.
- `comparison_key` for deterministic grouping.
- `collection='watching'`.
- `owner='user'`.
- `source='user_mention'`.
- `status='pending'`.
- updated `mention_count`, `last_seen_at`, `last_context`, and `updated_at`.

The helper result for a new runtime capture is `status='candidate_captured'`, with `film_id=null`, `candidate_id`, `has_verified_plot=false`, `evidence_level='candidate_only'`, and `allowed_reply_mode='natural_uncertainty'`.

If a later pre-reply check finds the same pending candidate but no canonical film, it returns `status='candidate_pending'` with the same non-plot evidence semantics.

Repeated runtime capture must update the active candidate instead of creating duplicate candidates. It may reset `failed` back to `pending` only while retry metadata allows it. It must not create a placeholder `films` row to satisfy `tracking.film_id`.

## Candidate Promotion

Promotion and enrichment are separate from runtime capture. Runtime helpers do not call LLMs or metadata services.

Title-first ingest may use `title_candidates` as an internal staging layer. This table is implementation substrate, not the public skill input contract.

Taste ingest accepted items must also enter through `title_candidates` first. They do not directly create `films` or `tracking`; canonical rows are created only by the promotion path.

Candidate processing is bounded and deterministic first:

1. Select a limited batch of `title_candidates.status IN ('pending','failed')`.
2. Group by deterministic keys such as `comparison_key`, `collection`, `owner`, and source.
3. Match exact or deterministic existing canonical films first.
4. Run LLM semantic dedupe only after deterministic blocking has narrowed the candidate set.
5. Promote only confident, no-risk results into `films` and `tracking`, then enrich promoted canonical films.
6. Set ambiguous, low-confidence, or risk-flagged results to `needs_review` without creating canonical rows.

LLM output is advisory and must fail closed. Auto-promotion requires an allowed decision, confidence at or above the configured threshold, a non-empty canonical title, and no risk flags such as season ambiguity, franchise ambiguity, short alias collision, multi-work collision, or metadata conflict. Any non-empty `risk_flags` must keep the candidate in `title_candidates.status='needs_review'` and must not create `films` or `tracking` rows.

## Legacy to v8 Mapping

| Legacy v7.3 field | v8 destination | Rule |
|-------------------|----------------|------|
| `collection` | `tracking.collection` | Preserve the legacy value for canonical films. Valid v8 values are `taste` and `watching`. |
| `status` | `tracking.status` | Map legacy `queued` to `tracking`. Preserve `tracking` and `watched`. Report legacy `dropped` as an anomaly instead of guessing. |
| `current_episode` | `tracking.current_episode` | Preserve the numeric progress value. |
| `total_episodes` | `tracking.total_episodes` | Preserve the numeric total episode value. |
| `notified_episode` | `tracking.notified_episode` | Preserve the numeric notification checkpoint. |
| `last_air_date` | `tracking.last_air_date` | Preserve the legacy date text. |
| `next_air_date` | `tracking.next_air_date` | Preserve the legacy date text. |
| Old runtime `title_only` user mentions | `title_candidates` | Migrate only deletion-safe legacy rows after backup. Preserve raw title, collection, owner, source, and audit mapping. |

The legacy fields listed above move out of `films` because they describe relationship or progress state. Initial migration may leave those columns in place, but v8 behavior must read their v8 destinations.

## Compatibility Notes

- `episodes` keeps the same natural uniqueness: `UNIQUE(film_id, season, episode_number)`.
- `episodes.film_id` remains a foreign key to `films(id)` with cascade delete in the v8 contract.
- Source ID uniqueness is partial, so multiple canonical rows without an ID remain valid only after promotion has confirmed they are distinct works.
- Ambiguous title handling belongs to candidate promotion and the reply guard contract. The schema supports ambiguity by staging raw observations before canonical film creation.
