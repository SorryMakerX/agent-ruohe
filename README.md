# agent-ruohe

若荷不是泛用助理，也不是单纯搜片工具；她是一个围绕影视资源、追更同步、剧情对话和观影偏好记忆运转的影迷搭子。

`agent-ruohe` 是若荷在 Hermes 上的公开能力分发与持续更新仓库。它承载的不是 Hermes 基座，而是若荷的能力层本身：插件、技能、定时任务、版本清单与更新说明，让部署在 Hermes 上的若荷可以在不重发基座镜像的前提下持续增强、修正与演进。

It is intentionally scoped to layers 2 and 3 only:

- agent runtime capabilities: plugins, skills, prompt/routing behavior, cron definitions
- update notification and rollout metadata: release manifest, component versions, cron versions, changelog

It does not ship the Hermes base image or container runtime.

## Install

Clone the repository into the Hermes home root:

```bash
git clone https://github.com/SorryMakerX/agent-ruohe.git "${HERMES_HOME:-$HOME/.hermes}/agent-ruohe"
```

Then sync distributed runtime files into the active Hermes layout:

```bash
rsync -a "${HERMES_HOME:-$HOME/.hermes}/agent-ruohe/plugins/" "${HERMES_HOME:-$HOME/.hermes}/plugins/"
rsync -a "${HERMES_HOME:-$HOME/.hermes}/agent-ruohe/skills/" "${HERMES_HOME:-$HOME/.hermes}/skills/"
cp "${HERMES_HOME:-$HOME/.hermes}/agent-ruohe/cron/jobs.json" "${HERMES_HOME:-$HOME/.hermes}/cron/jobs.json"
hermes gateway restart
```

If you already have custom cron jobs, back up `cron/jobs.json` before replacing it.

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
3. Sync `plugins/`, `skills/`, and `cron/jobs.json` into the active Hermes home layout
4. Restart or reload runtime surfaces that need the new files
5. Report update summary from `CHANGELOG.md` or `manifests/release.json`

## Initial Version

- release version: `2026.05.28.1`
- channel: `stable`

## Verification

Individual plugin-level verification still happens inside each component, especially `plugins/film-ruohe`.

For the current film-ruohe runtime plugin, focused verification is:

```bash
cd ${HERMES_HOME:-$HOME/.hermes}/hermes-agent
scripts/run_tests.sh tests/plugins/test_film_ruohe_plugin.py tests/plugins/test_film_ruohe_detector_gate.py
python3 -m py_compile ${HERMES_HOME:-$HOME/.hermes}/plugins/film-ruohe/*.py
```
