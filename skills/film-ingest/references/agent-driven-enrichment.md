# Agent-Driven Enrichment

The `survey()` function and `--action survey` CLI action form the agent-driven enrichment path. This replaces the legacy `search_all()` auto-routing path which made fuzzy source-selection decisions inside scripts.

## Why This Exists

The legacy `search_all()` in `review_pool/__init__.py` applies hardcoded gates:

- `_should_try_tvmaze(title, eng)` — requires `eng` non-empty or Chinese title to contain episode hints ("第/季/集/s1")
- `_is_western(country)` / `_is_japanese(country)` — country-based routing

These gates fail silently. Example: "老友记" (Friends) → `_is_western("美国")` returns True, but `_should_try_tvmaze("老友记", "")` returns False because no `eng` was passed. TVMaze lookup is skipped, episodes table stays empty, agent never knows.

## The Flow

```
agent calls:
  film_ingest.py --action survey --film-ids 76

returns:
  {
    "schema": "film_ingest_survey.v1",
    "films": {
      "76": {
        "title": "老友记",
        "eng": "Friends",           # auto-extracted from original_title
        "douban": { "found": true, "id": "1393859", "country": "美国", ... },
        "bangumi": { "found": true, "candidates": [...] },
        "tvmaze": { "found": true, "candidates": [{"id": "431", "title": "Friends", ...}] },
        "hints": { "douban_country": "美国", "has_english_title": true }
      }
    }
  }

agent reviews → makes decisions → writes source_selections:
  {
    "76": {
      "douban_id": "1393859",
      "tvmaze_id": "431",
      "reason": "Western series, country=美国, Friends 1994 exact match",
      "risk_flags": []
    }
  }

agent enriches:
  film_ingest.py --action enrich --film-ids 76 --source-selections /tmp/selections.json
```

## Key Design Principle

**Scripts survey; agent selects.** `survey()` searches all three sources and returns raw candidates. It never gates, never routes, never decides. The agent owns every fuzzy decision:

- Is this a series needing episodes? → agent checks douban country/media_type
- Does TVMaze candidate match? → agent compares year, title, language
- Which sources to enrich from? → agent writes explicit source_selections

### Branch Entry Handling

When douban returns only branch entries (season 2, OVA, "新编集版") and no main season 1 listing, the agent **must still select a douban candidate**. Branch entries share the same genres, country, staff, and ratings as the main work. Skipping douban because "no main entry exists" is a decision error — it leaves the work with zero Chinese metadata when a branch entry would have provided it.

Select the best branch entry (prefer earliest season over OVA/special), set `risk_flags: ["branch_entry"]`, and still enrich with it. The `branch_entry` flag is informational — it does not block enrichment.

### Country-Based Supplementary Source Selection

After picking a douban candidate (even a branch), survey will return the country field from douban. Use it to decide supplementary sources:

| douban country | Supplementary source |
|---|---|
| Japan | bangumi (+ tvmaze optional) |
| 美国 / 英国 / 欧美 | tvmaze |
| 中国大陆 / 香港 / 台湾 | douban alone |
| 韩国 | douban alone (tvmaze optional) |

The douban_id + supplementary ID can be combined in a single source_selections entry. Example for a Japanese anime with only branch douban entries:

## Pitfalls

### Survey timeouts on Douban lookups

`--action survey` can take 30-60s for Douban searches. Always wrap with `timeout 60` — 30s is often insufficient and causes premature failures that waste a full retry cycle.

### Survey misses films found via tag API

`--action survey` uses a different Douban search path than `j/search_subjects`. A film discovered via tag API with a confirmed douban_id may still return `douban: {found: false}` from survey. Skip survey and enrich directly with a manual source-selections file containing the known douban_id.

### Source selection JSON must include reason + risk_flags

The `--source-selections` file for `--action enrich` is validated by `ingest_decisions.validate_source_selection_mapping()`. When any source ID is provided, the payload **must** also include:

- `reason` (non-empty string)
- `risk_flags` (list of strings; use `[]` if none)

Minimal valid format:

```json
{
  "77": {
    "douban_id": "30253116",
    "bangumi_id": "140001",
    "reason": "Japanese anime. Douban returned only Re:Zero S2 (branch). Selected S2 for base Chinese metadata + Bangumi main entry for episode data.",
    "risk_flags": ["branch_entry"]
  }
}
```

## `eng` Extraction (Survey Hint Only)

`cmd_survey()` auto-extracts an English title from `films.original_title` by scanning comma-separated parts for all-ASCII strings that differ from the primary title. E.g. `original_title="老友记,Friends,六人行,老友记 第一季"` → `eng="Friends"`.

This is a **hint for the agent**, not an automated routing decision. The agent may use it when assessing TVMaze candidates, but the survey output also includes the raw Chinese title for cases where the English extraction is wrong or missing. The agent must still verify the match.

**Note**: the `eng` extraction lives only in `cmd_survey()` (survey path). The `enrich_promoted_films()` function does NOT extract `eng` or pass it to `search_all()` — enrichment without `--source-selections` gets douban-only data. This is intentional: auto-enrichment without agent decisions should not attempt fuzzy secondary-source matching.

## Legacy Path

`search_all()` with auto-routing is preserved for backward compatibility but marked as legacy in its docstring. New flows should use `survey()` + explicit `--source-selections`.
