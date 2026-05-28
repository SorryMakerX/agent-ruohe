# Retrieval Architecture

## Runtime Shape

```text
user question
  -> hermes activates film-memory
  -> identify query type
  -> extract title / season / episode only if needed
  -> resolve to canonical work if possible
  -> read the minimum needed fields from data/film/film_tracker.db
  -> answer directly from those fields
```

## Read Sources

- `films`
- `tracking`
- `episodes`
- `title_candidates`

## Query Type To Table Map

- plot -> `episodes`, fallback `films`
- status -> `tracking`
- memory presence -> `films`, fallback `title_candidates`

## Non-Goals

`film-memory` does not:

- write candidates
- promote titles
- enrich metadata
- search remote sources
- create new DB files
