# Plot Escalation: DB → Bangumi → Wiki

When `episodes.summary` is NULL for the target episode(s), follow this path. Never guess from
memory — guessing wrong and then changing your answer erodes trust fast.

## Step 1: Check local DB

Query `episodes.summary` for the target film/season/episode. If non-NULL, answer from it.

## Step 2: Bangumi API (preferred)

Every enriched film has `films.bangumi_id`. Bangumi is the user's configured external source.

```
GET https://api.bgm.tv/v0/episodes?subject_id={bangumi_id}&limit=50
User-Agent: Ruohe/FilmTracker (hermes personal project)
```

Key fields in response:
- `sort` — absolute episode number across all seasons
- `name` / `name_cn` — episode title
- `description` — plot summary (may be NULL for currently-airing shows)

Map Bangumi's `sort` to the user's season/episode framing. Bangumi uses absolute numbering.

## Step 3: Work-specific Wiki (fallback)

For anime with established wiki coverage, try the Fandom/MediaWiki API:

```
GET https://{wiki}.fandom.com/api.php?action=parse&page={arc_name}&prop=text&format=json&formatversion=2
User-Agent: Mozilla/5.0
```

Strip HTML tags with `re.sub(r'<[^>]+>', ' ', text)` then search for keywords.

Only use this for works where you know the wiki has structured arc/chapter coverage.

## Step 4: No data anywhere

Tell the user honestly. For currently-airing shows this is expected — Bangumi won't have
descriptions until after broadcast. Say something like:

"这集的内容目前数据库和 Bangumi 都只有标题，等播出后有了详细信息我再跟你细聊。"

## Re:Zero Case Study (2026-05-27)

Bangumi id 547888 = Re:从零开始的异世界生活 第四季 丧失篇 (S04 / Arc 6).

S04E08+ (Bangumi sort 74+) have titles but no descriptions — currently airing.

User asked about 486 losing his memory in the Watchtower. DB had no summary, Bangumi had
no description. Agent guessed from memory twice (two different wrong explanations) before
user demanded a proper search.

Correct answer (from Wiki): Rui Arneb (暴食大罪司教, Satiation aspect of Gluttony) used her
Authority to consume Subaru's existence/memories after learning about Return by Death.

Lesson: when DB + Bangumi are both empty, say so immediately instead of guessing. If the
user pushes ("能不能好好查查"), try the wiki as step 3, but be transparent about what
you're doing.
