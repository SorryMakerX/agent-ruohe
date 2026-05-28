# Source Rules

This reference defines how enrichment sources may support `film-ingest` without taking over identity judgment.

Source handling begins only after the work identity is already stable.

## Source Ownership

- **Douban** owns primary work metadata such as title, year, country, genres, director, plot, score, and comments.
- **Bangumi** can supply anime / Japanese drama episode data and supporting IDs.
- **TVMaze** can supply western-series episode data and supporting IDs.
- **Recap** is fallback-only when stronger local or primary summaries are weak or missing.

## Priority Matrix

| Work Type | Preferred Episode Source | Preferred Base Metadata |
|-----------|--------------------------|-------------------------|
| Western series | TVMaze | Douban |
| Japanese anime | Bangumi | Douban |
| Japanese live-action | Bangumi | Douban |
| Chinese drama / movie | Douban unless explicit fallback is required | Douban |

## Hygiene Rules

- secondary sources fill gaps; they do not overwrite stronger primary identity fields
- secondary titles must not replace a stable chosen canonical title
- weak summaries must not overwrite reliable existing summaries
- source search results are candidates, not identity decisions
- identity correctness outranks enrichment completeness
- when identity is still unstable, stop before enrichment rather than using source search to guess the work

## Explicit Selection Rules

- same-title collisions must be disambiguated before enrichment
- sequel / remake / spin-off confusion must block auto-selection
- ambiguous search results require explicit source-id choice by Hermes
- `needs_review` or no enrichment is better than wrong enrichment
- current implementation must not silently fall back to the first Bangumi or TVMaze search result
- when Douban is unavailable, Hermes may explicitly choose a `bangumi_id` or `tvmaze_id` as the primary enrichment identity
- once a primary source identity is fixed, secondary IDs may only be used to fill missing fields
