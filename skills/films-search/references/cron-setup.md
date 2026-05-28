# Cron Job Setup for Films Search

**Job ID:** `243edeffe027`
**Schedule:** `0 0 * * 0` (weekly on Sunday at 00:00)
**Mode:** Skill-driven cron job.

## Current Job Shape

The active cron entry loads the `films-search` skill and asks the agent to run one local source-maintenance pass. It is no longer a raw shell-script cron wrapper.

## Runtime Source Of Truth

- Active cron definition: `~/.hermes/cron/jobs.json`
- Runtime registry: `~/.hermes/skills/films-search/registry/sources.json`
- Search entrypoint: `~/.hermes/skills/films-search/search.js`

## Notes

- Source health is judged against each source's current `health` block in `sources.json`.
- Replacement domains must be verified before registry changes are written.
- Historical helper logs under `~/.hermes/cron/output/` are archival, not the active control path.

## Next Run

Check with: `hermes cron list`
