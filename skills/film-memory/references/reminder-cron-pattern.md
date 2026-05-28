# Reminder Cron Design Pattern

## Principle

Reminder cron jobs are **pure read** — they check for updates and notify, doing zero writes.

## Skill Selection

Always use `film-memory` (read-only) for reminder crons, never `film-ingest`.
film-memory's constraint "never mutate films, tracking, or title_candidates" aligns perfectly with reminder-only behavior. Using film-ingest here creates a constraint conflict that confuses the agent.

## Dual-Table Query

Do NOT rely on `tracking.next_air_date` alone — it's often stale or NULL.
Always LEFT JOIN `episodes` to get actual airdates:

```sql
SELECT f.id, f.title, t.current_episode, t.notified_episode, t.next_air_date,
       e.season, e.episode_number, e.airdate
FROM tracking t
JOIN films f ON t.film_id = f.id
LEFT JOIN episodes e ON e.film_id = f.id AND e.airdate = date('now')
WHERE t.collection = 'watching' AND t.status = 'tracking'
```

## Judgment Tiers

1. episodes.airdate = today → always remind (ground truth from TVMaze sync)
2. tracking.next_air_date = today (no episodes match) → remind as fallback
3. current_episode > notified_episode → catch-up reminder
4. None of the above → [SILENT]

## Anti-Pattern: Self-Writing Reminders

Do NOT have the reminder cron UPDATE tracking itself. The reminder reading tracking and then writing to it creates a circular dependency. Episode data sync belongs in a separate pipeline (e.g., as a post-processing phase in film-candidate-auto-ingest, or its own sync cron).

## Cron Consolidation

User prefers fewer cron jobs. When adding new recurring work, evaluate:
- Can it be a post-processing phase in an existing job?
- Does it need its own schedule or can it piggyback?
- Only create a new cron if cadence or skill requirements genuinely diverge.
