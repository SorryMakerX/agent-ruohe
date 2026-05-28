# agent-ruohe

`agent-ruohe` is a standalone runtime repository for the Ruohe agent capability layer.

It is intentionally scoped to layers 2 and 3 only:

- agent runtime capabilities: plugins, skills, prompt/routing behavior, cron definitions
- update notification and rollout metadata: release manifest, component versions, cron versions, changelog

It does not ship the Hermes base image or container runtime.

## Repository Layout

```text
agent-ruohe/
  plugins/
    film-ruohe/
  skills/
    film-ingest/
    film-memory/
    films-search/
    pan-manager/
    ruohe-admin/
  cron/
    jobs.json
  manifests/
    release.json
    components.json
    cron.json
  docs/
    update-policy.md
    cron-policy.md
  CHANGELOG.md
  LICENSE
```

## What This Repo Owns

- `plugins/film-ruohe`: prompt-only runtime routing plugin for film capture and retrieval guidance
- `skills/film-ingest`: write-side film ingest workflow
- `skills/film-memory`: read-side film database query workflow
- `skills/films-search`: resource search workflow
- `skills/pan-manager`: pan transfer and offline workflow
- `skills/ruohe-admin`: runtime update/check/reload management workflow
- `cron/jobs.json`: distributed default cron definitions
- `manifests/*.json`: machine-readable release/update metadata

## Update Model

This repository is designed to be pulled by a higher-level management skill such as `ruohe-admin`.

Recommended update flow:

1. Compare current local runtime version with `manifests/release.json`
2. Pull the latest repository state
3. Sync runtime files into the active Hermes home layout
4. Restart or reload runtime surfaces that need the new files
5. Report update summary from `CHANGELOG.md` or `manifests/release.json`

## Initial Version

- release version: `2026.05.28.1`
- channel: `stable`

## Verification

This scaffold is a repository draft. Individual plugin-level verification still happens inside each component, especially `plugins/film-ruohe`.

For the current film-ruohe runtime plugin, focused verification is:

```bash
cd /home/nb_don/.hermes/hermes-agent
scripts/run_tests.sh tests/plugins/test_film_ruohe_plugin.py tests/plugins/test_film_ruohe_detector_gate.py
python3 -m py_compile /home/nb_don/.hermes/plugins/film-ruohe/*.py
```
