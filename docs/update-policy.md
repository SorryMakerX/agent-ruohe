# Update Policy

`agent-ruohe` is updated as a runtime capability bundle.

Rules:

1. Runtime-facing changes should increment `manifests/release.json`.
2. Plugin/skill/cron version changes should also update `manifests/components.json` or `manifests/cron.json`.
3. User-facing update summaries belong in `CHANGELOG.md` and `release.json`.
4. Pull/reload/sync workflows should be owned by `ruohe-admin`, not by each runtime plugin separately.
5. Distributed runtime updates are not complete until active Hermes `plugins/`, `skills/`, and approved `cron/jobs.json` have been synced from the repository checkout.
