# Query Before Reply

## Rule

For `film-memory`, the shortest valid route is:

`question -> query type -> title/scope -> DB fields -> answer`

Do not add extra interpretation layers if the fields already answer the question.

## Canonical Database

- database name: `film_tracker.db`
- relative path: `data/film/film_tracker.db`
- never create or guess `film_memory.db` or `film-memory.db`

## Fastest Lookup Routes

### 1. Plot Query

Examples:

- `第三季第七集讲了什么`
- `这电影讲了什么`

Lookup route:

1. resolve title to canonical work in `films`
2. if episode-scoped, read `episodes.summary`
3. otherwise read `films.plot`
4. answer only from the retrieved text

Needed fields:

- `films.id`
- `films.title`
- `films.plot`
- `episodes.summary`
- `episodes.season`
- `episodes.episode_number`

### 2. Status Query

Examples:

- `什么时候播`
- `昨天更了没`
- `更新到第几集了`
- `完结了吗`

Lookup route:

1. resolve title to canonical work in `films`
2. read one matching `tracking` row
3. answer directly from progress / date fields

Needed fields:

- `tracking.current_episode`
- `tracking.total_episodes`
- `tracking.last_air_date`
- `tracking.next_air_date`
- `tracking.status`

### 3. Memory Presence Query

Examples:

- `你记得这部吗`
- `我提过它吗`
- `有记录吗`

Lookup route:

1. try canonical work in `films`
2. if absent, check pending state in `title_candidates`
3. answer only presence / pending / absent

Needed fields:

- `films.id`
- `films.title`
- `tracking.collection`
- `tracking.owner`
- `tracking.status`
- `title_candidates.id`
- `title_candidates.status`
- `title_candidates.raw_title`

## Answer Shape Rules

- plot query -> only plot facts
- status query -> only dates, episode counts, or progress state
- memory presence query -> only remembered / pending / absent state
- if ambiguous -> ask one clarification question only
