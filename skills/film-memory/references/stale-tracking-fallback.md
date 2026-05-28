# Stale Tracking Fallback

When `tracking` has NULL or stale air-date fields, use `episodes.airdate` as the ground truth.

## Case Study: Re:Zero S4 (2026-05-26)

**Situation:** User asked "Re0 第四季每周几点更新". Tracking showed `current_episode=0, next_air_date=NULL`. General knowledge said "Re:Zero only has 3 seasons". User corrected: "第四季已经有了一集".

**What went wrong:** Agent trusted general knowledge over database. The `episodes` table already had S4 rows (S4E01–S4E11) from TVMaze sync — the tracking table was just stale.

**Correct approach:**
1. User mentions a season number → query `episodes` table first, not tracking.
2. Let `SELECT season, episode_number, airdate FROM episodes WHERE film_id=? ORDER BY season DESC` tell you what seasons exist.
3. If DB says S4 and you think S3, believe the DB.

## Deriving Weekly Schedule from episodes.airdate

When `tracking.next_air_date` is NULL but episodes have airdates:

```sql
SELECT season, episode_number, airdate
FROM episodes
WHERE film_id = ? AND airdate IS NOT NULL
ORDER BY season DESC, episode_number DESC
LIMIT 6
```

From the most recent 2–3 airdates, compute the gap between consecutive episodes to derive cadence (e.g., 7 days = weekly). Then project the next episode date.

### Re:Zero actual output:
```
S4E08  2026-05-27  (Wednesday)
S4E07  2026-05-20  (Wednesday)
S4E06  2026-05-13  (Wednesday)
```
Gap: 7 days. Pattern: every Wednesday. Next: S4E08 on 2026-05-27.

## Updating tracking from conversation

When the user confirms their actual progress (e.g., "我才看完一集" = watched up to S4E07), update tracking in the same turn:

```sql
UPDATE tracking
SET current_episode = <confirmed>,
    total_episodes = <from episodes count or estimate>,
    last_air_date = <latest aired>,
    next_air_date = <next projected>,
    status = 'tracking',
    updated_at = datetime('now')
WHERE film_id = ?
```

Note: the `status` column has a CHECK constraint allowing only `'tracking'` or `'watched'`. Do not use `'airing'` or other values.
