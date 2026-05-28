---
name: ruohe-admin
description: Manage the agent-ruohe runtime bundle update, reload, and version reporting workflow.
---

# Ruohe Admin

Use this skill when the request is about checking runtime updates, pulling the latest `agent-ruohe` repository state, reloading runtime files, or telling the user what changed.

It does not replace business skills such as film-ingest, film-memory, films-search, or pan-manager.

## What It Owns

- checking the local runtime bundle version
- comparing local runtime state with the latest release manifest
- pulling latest repository changes
- coordinating plugin/skill/cron reload steps
- summarizing update notes to the user

## Canonical Repository Assumption

The local runtime bundle should be a git checkout of the public `agent-ruohe` repository.

Recommended local path:

```bash
${HERMES_HOME:-$HOME/.hermes}/agent-ruohe
```

## How to Run

Use these commands exactly.

| Need | Command |
| --- | --- |
| Check local runtime git status | `git -C "${HERMES_HOME:-$HOME/.hermes}/agent-ruohe" status --short` |
| Pull latest runtime changes | `git -C "${HERMES_HOME:-$HOME/.hermes}/agent-ruohe" pull --ff-only` |
| Sync plugins into active Hermes path | `rsync -a "${HERMES_HOME:-$HOME/.hermes}/agent-ruohe/plugins/" "${HERMES_HOME:-$HOME/.hermes}/plugins/"` |
| Sync skills into active Hermes path | `rsync -a "${HERMES_HOME:-$HOME/.hermes}/agent-ruohe/skills/" "${HERMES_HOME:-$HOME/.hermes}/skills/"` |
| Replace distributed cron job set | `cp "${HERMES_HOME:-$HOME/.hermes}/agent-ruohe/cron/jobs.json" "${HERMES_HOME:-$HOME/.hermes}/cron/jobs.json"` |
| Read current release manifest | `python3 - <<'PY'
import json, pathlib, os
path = pathlib.Path(os.environ.get('HERMES_HOME', pathlib.Path.home() / '.hermes')) / 'agent-ruohe' / 'manifests' / 'release.json'
print(path.read_text(encoding='utf-8'))
PY` |
| Restart Hermes gateway after runtime changes | `hermes gateway restart` |

## Procedure

1. Confirm the local checkout exists at `${HERMES_HOME:-$HOME/.hermes}/agent-ruohe`.
2. Read `manifests/release.json` and compare with the user's current runtime state if requested.
3. Run `git -C "${HERMES_HOME:-$HOME/.hermes}/agent-ruohe" pull --ff-only`.
4. If the pull reports changes, sync `plugins/` and `skills/` into the active Hermes home layout.
5. If cron definitions changed and the user accepts the distributed default set, replace `cron/jobs.json`.
6. Tell the user what changed using `CHANGELOG.md` or `release.json`.
7. If runtime-facing files changed, run `hermes gateway restart`.

## Pitfalls

- Do not invent alternate update commands.
- Do not use destructive git commands such as `reset --hard`.
- Do not claim the runtime updated if `git pull --ff-only` failed.
- Do not treat plugin-local admin skills as the source of truth; runtime management is centralized here.
- Do not overwrite a user's custom cron jobs silently; tell them before replacing `cron/jobs.json`.

## Verification

- Verify command exit status.
- If the pull applied changes, verify `hermes gateway restart` also exits successfully.
- Report update summary from `CHANGELOG.md` or `manifests/release.json` instead of vague “updated successfully” wording.
