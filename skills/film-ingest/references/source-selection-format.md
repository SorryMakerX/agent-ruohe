# Enrichment Source Selection Format

The `--source-selections` JSON file used with `--action enrich`.

## Validated by

`ingest_decisions.validate_source_selection_mapping()` → `validate_source_selection()`

## Schema

Top level: object keyed by `film_id` (as string).

```json
{
  "<film_id>": {
    "douban_id": "1393859",
    "tvmaze_id": "431",
    "bangumi_id": "3864",
    "reason": "non-empty explanation",
    "risk_flags": []
  }
}
```

## Allowed source keys

- `douban_id` — string
- `tvmaze_id` — string
- `bangumi_id` — string

At least one must be present and non-empty.

## Required when any source ID is provided

- `reason` — non-empty string explaining why these IDs were selected
- `risk_flags` — list of non-empty strings (use `[]` for none)

## Common errors

| Error | Cause |
|---|---|
| `source selection with ids must include non-empty reason` | Missing or empty `reason` field |
| `source selection has unsupported fields` | Unknown keys in the selection object |
| `douban_id must be a non-empty string when provided` | ID value is null, empty, or wrong type |

## Example (minimal valid)

```json
{
  "76": {
    "douban_id": "1393859",
    "tvmaze_id": "431",
    "reason": "Friends S01 Douban + TVMaze canonical",
    "risk_flags": []
  }
}
```
