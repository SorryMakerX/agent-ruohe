# Taste Auto-Discovery Cron Flow

The `film-taste-ingest` cron job discovers new works for Ruohe's taste collection. This reference documents the agent-owned discovery pipeline that precedes the review output (see `taste-review-format.md` for output format).

## Full Pipeline

### Phase 1: Extract Taste Keywords

From the agent's `domain_knowledge` system prompt (`<favorites>` director evaluations, `<masterpieces>` core insights), extract 2-3 taste keywords. These are aesthetic traits, not genres:

- Good: "存在主义寓言", "赛博朋克视觉", "怪诞美学", "IMAX级别视听", "限制级动画", "身体恐怖", "冷峻科幻", "时空错位情感"
- Bad: "科幻", "动画", "动作片"

Convert 1-2 keywords into Douban-searchable Chinese terms (e.g. "存在主义" → "存在主义 科幻 高分", "怪诞美学" → "怪诞 身体恐怖 高分").

### Phase 2: Douban Discovery

Search Douban high-rated lists. **Use the tag API first** — it's the most reliable path:

```bash
# Working: tag-based search API
curl ... "https://movie.douban.com/j/search_subjects?type=movie&tag=<URL_ENCODED_TAG>&sort=rank&page_limit=30"
```

The `subject_suggest` API (`/j/subject_suggest?q=...`) is **unreliable** — consistently returns `[]` even for common queries like "沙丘". Do not rely on it for discovery. Use `j/search_subjects` with tags like `邪典`, `科幻`, `惊悚`, `动画` sorted by `rank` for high-rated results.

Search multiple tag combinations to build a candidate pool. For each candidate found via tag API, record: title, year, Douban ID, rating.

If `j/search_subjects` returns nothing useful, fall back to web_search (Bing/Google) for Douban lists, then verify individual IDs. If web_search is also dry, use agent knowledge of films matching taste keywords.

### Phase 2.5: Verify Douban IDs Independently

The `--action survey` step in Phase 3 may fail to find Douban candidates even for films that exist on Douban (the survey function's internal search differs from `j/search_subjects`). If you discovered a film via tag API with a confirmed douban_id, **do not rely on survey to rediscover it**. Instead, after `--action apply`, skip survey and go directly to enrich with a manual source-selections file containing the known douban_id:

Check local DB for existing entries:
```sql
SELECT id, title FROM films WHERE douban_id IN (...) OR normalized_title IN (...)
```

Exclude any already in `tracking WHERE collection='taste' AND owner='ruohe'`.

### Phase 3: Random Select & Ingest

From remaining candidates, randomly pick one. Run the standard film-ingest pipeline:

1. INSERT into `title_candidates` with `collection='taste', owner='ruohe', source='auto_taste'`
2. `film_ingest.py --action prepare` → `--action decide` → `--action apply`
3. `--action survey --film-ids <new_film_id>` (MUST use film ID from apply output, not candidate ID)
4. `--action enrich --source-selections <file>`

### Phase 4: Output Review

Write the review in the format specified by `taste-review-format.md`. If no good candidate found, output `[SILENT]`.

## Constraints

- Max 1 film per run
- No hard picks — `[SILENT]` if nothing fits
- Never duplicate existing taste films or domain_knowledge favorites
- Douban score below ~5.5 is a yellow flag; below ~4.5 is a hard skip (unless the film is culturally significant in the taste axis)
- All search/dedup failures must fail closed — wrong identity is worse than no pick

## Common Pitfalls

### Douban `subject_suggest` API is dead (returns `[]` for everything)

The `/j/subject_suggest?q=...` endpoint consistently returns empty `[]` — even for queries like "沙丘" that have obvious matches. **Never rely on it.** Use `j/search_subjects` with tag-based queries instead. Tags: `科幻`, `邪典`, `惊悚`, `动画`, `恐怖`, `黑色` — combine with `sort=rank` for quality sorting. This is the most reliable discovery path.

### Douban direct HTML scraping is blocked

Direct HTTP requests to `movie.douban.com/subject/<id>/` without full browser cookies return login-wall pages. Use `j/subject/<id>/` for minimal JSON (title only) or let `film_ingest.py --action enrich` handle the full data pull via its internal Douban integration.

### Survey can't find films discovered via tag API

`--action survey` uses a different internal search than `j/search_subjects`. A film found via tag API (with confirmed douban_id) may still return `douban: {found: false}` from survey. When this happens, skip survey entirely — create a source-selections file with the known douban_id and run `--action enrich` directly. The enrich pipeline has its own Douban integration that works with explicit IDs.

### Survey timeouts

`--action survey` can take 30-60s for Douban lookups. Use `timeout 60` to avoid premature failures. 30s is often insufficient.
