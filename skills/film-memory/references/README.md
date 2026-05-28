# Film Memory References

`film-memory` is a direct DB lookup skill.

Keep the workflow in `SKILL.md` short. Use these references only for field maps, fastest lookup routes, and verification examples.

## Active References

- `db-schema-read.md`
  - exact readable fields in `films`, `tracking`, `episodes`, `title_candidates`
- `query-before-reply.md`
  - shortest route from question type to fields
- `retrieval-architecture.md`
  - compact end-to-end chain
- `verification.md`
  - trigger and answer-shape examples

## Principle

The agent should:

1. identify the question type
2. extract the minimum inputs
3. read the minimum fields from `data/film/film_tracker.db`
4. answer only from those fields
