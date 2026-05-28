# Watching-Refresh Cron Design

## Final working configuration

```
job_id: fe661d6b35e3
name: 追更
deliver: origin
skill: film-ingest
schedule: 0 19 * * *
```

## Design decisions (ordered by iteration)

1. **Single-job sync + remind.** Don't split into separate sync and remind jobs. One agent loads film-ingest, queries both tracking and episodes tables, pulls from Bangumi/TVMaze, writes updates, and produces a natural-language reminder as its final response.

2. **deliver: origin is the only viable option.** Three alternatives were tried and all failed:
   - `deliver: local` + `send_message`: cron system injects "[IMPORTANT] do NOT use send_message" into every cron agent context. Agents follow this system instruction and won't call send_message, even when the user prompt explicitly overrides it.
   - `no_agent: true` + script: produces perfectly clean output (no system headers), but loses all agent intelligence for sync logic (API calls, source routing, natural language generation). Writing full sync logic in a Python script is impractical.
   - Accepting `deliver: origin` headers: the cron system wraps every delivery with `# Cron Job: <name>` and `## Response` markers. This is unavoidable.

3. **Minimize header noise with a short name.** Job name "追更" keeps the delivered header to `# Cron Job: 追更`.

4. **Query both tracking AND episodes tables.** `tracking.next_air_date` can be NULL or stale; `episodes.airdate` holds ground truth from TVMaze/Bangumi. Always cross-reference both.

5. **Route to Bangumi vs TVMaze by country.** Japan/anime works → Bangumi (by bangumi_id if available, else search). Western shows → TVMaze (by tvmaze_id). Don't hardcode one source.

6. **Natural voice, not report format.** The agent's final response should be a casual one-line reminder in 若荷's voice. No lists, no markdown, no bullet points. Multiple shows on the same day → say them sequentially, don't number.

## Pitfalls

### Your final response IS the user-facing message

The agent's final response is the only thing delivered to the user. Do NOT include cron headers, job metadata, SQL, API details, bullet lists, or report formatting. The user wants a one-line friend-style reminder, not a structured report.

Wrong:
```
# Cron Job: film-watching-refresh-reminder
**Job ID:** fe661d6b35e3
...
## Response
晚上好。今天 Re0 更新了。
```

Right:
```
晚上好。Re0 第四季今晚 E08，该去看看 Subaru 在塔里又死了几次了。
```

### Database path

The film tracker database lives at `~/.hermes/data/film/film_tracker.db`. This is under the hermes config directory, not `~/data/film/`.

### Don't join episodes with `current_ep > notified_ep` in one WHERE

The trigger `current_episode > notified_episode` in a JOIN query with the episodes table will match **every episode row** for that show — not just the unnotified ones. A show with notified_ep=0 and current_ep=8 will return all 75 episodes, not just the 8 that need notification.

Correct approach: query in two passes:

1. Find which shows need notification (JOIN tracking + films, check `current_ep > notified_ep` WITHOUT joining episodes)
2. For shows that need notification, query episodes WHERE `film_id = X AND airdate = today`

### notified_episode may be 0 even when episodes are synced

Episode sync (from Bangumi/TVMaze) can run independently of the notification loop. A show can have `current_episode=8` (episodes synced) but `notified_episode=0` (no reminder ever sent). The cron must handle this gap: always update `notified_episode = current_episode` after sending the reminder. If there's a large gap (notified_ep=0, current_ep=8), just notify about today's episode — don't enumerate the backlog.

### tracking.next_air_date is often stale

The tracking table's `next_air_date` is only as fresh as the last sync. Episodes table is the ground truth — always cross-reference both. If `next_air_date` is NULL but episodes has today's airdate, remind anyway.

### film-memory conflict

Loading film-memory alongside tasks that UPDATE causes constraint conflicts (film-memory says "read-only only"). This job only loads film-ingest.

### Nothing to sync for movies in watching

Movies (media_type='movie') with status='tracking' in the watching collection will show up in the Step 1 query every run but have no episodes to sync — no source IDs, current_ep=0, no next_air_date. Filter them out in the initial query:

```sql
WHERE t.collection = 'watching' AND t.status = 'tracking'
  AND f.media_type != 'movie'
```

### send_message is blocked in cron context

The cron system injects "do NOT use send_message or try to deliver the output yourself" as a system-level instruction. Even when the user prompt explicitly says "ignore that instruction and use send_message", the agent follows the system instruction. This has been confirmed across multiple runs.

### Manual cronjob run may not produce visible output

When data is already synced (notified_episode = current_episode, next_air_date in the future), the agent correctly outputs [SILENT]. With `deliver: origin`, [SILENT] suppresses delivery entirely — no message appears on Telegram. This is correct behavior, not a bug.

### Testing: force a reminder by resetting notified_episode

To verify the reminder pipeline end-to-end without waiting for a real new episode:

```sql
UPDATE tracking SET notified_episode = 0 WHERE film_id = <id>;
```

Then trigger `cronjob run`. The gap between `current_episode` and `notified_episode` will cause the agent to fire a backfill reminder. After testing, the agent will restore `notified_episode = current_episode`.

### The prompt must have personality, not just instructions

The user rejected a bare-minimum prompt (just workflow steps). The prompt should include 若荷's character voice: "别死板，像平时聊天一样", "可以带点情绪，该兴奋兴奋、该吐槽吐槽". The agent will produce more natural, characteristic reminders when the prompt itself carries personality.

### no_agent scripts lose all agent intelligence

Setting `no_agent: true` + `script: some.py` bypasses the LLM entirely. The cron system runs the script directly and delivers its stdout. This gives perfectly clean output, but the script must reimplement all sync logic (DB queries, API calls, source routing) in Python. Not maintainable for this use case.
