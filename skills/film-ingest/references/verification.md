# Verification

Use this reference to judge whether `film-ingest` is designed and executed correctly.

## Trigger Checks

Should trigger:

- a natural-language work title should become local film memory
- a shorthand or fuzzy title must be completed before safe ingest
- a title may belong either to the user side or ruohe side and needs internal routing
- a stable canonical work needs metadata enrichment after identity is already settled

Should not trigger:

- plot or episode Q&A from existing memory
- update/reminder-only reads
- resource search or pan transfer
- freeform recommendation without any write goal

## Execution Checks

Good execution means:

- the public contract starts from title input, not payload input
- the agent starts from title understanding and internal side mapping before any write
- identity resolution happens before any canonical write
- local dedupe happens before source search defines anything
- ambiguous or risky groups fail closed to review or skip
- source IDs or source choices remain internal helper artifacts, not public caller requirements
- scripts are treated as deterministic helpers, not as the owner of work identity
- final state in `films`, `tracking`, and `title_candidates` matches the chosen outcome

## Anti-Patterns

Bad `film-ingest` design includes:

- turning `SKILL.md` into a shell-command manual
- exposing payload-first helper contracts as if they were the skill input
- burying the real workflow under JSON schema and edge-case notes
- letting scripts decide identity instead of the agent
- auto-promoting fuzzy hits because they look close enough
- treating external search results as canonical truth without selection
- mixing refresh/reminder/cron responsibilities into the ingest skill's main flow
- exposing a decision schema without saying when the agent should use each path

## Minimal Review Questions

Ask these after any rewrite:

1. Can an agent tell when `film-ingest` applies from frontmatter alone?
2. Can an agent follow the main workflow without first opening references?
3. Is the public input model just the title, with side mapping internalized?
4. Are dense contracts and long examples moved out of `SKILL.md`?
5. Is identity judgment clearly agent-owned?
6. Would ambiguity stop promotion instead of leaking into wrong canonical writes?

If any answer is no, the rewrite is incomplete.
