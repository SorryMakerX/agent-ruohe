# Cron Policy

`cron/jobs.json` in this repository represents the distributed default job set for the Ruohe runtime layer.

Rules:

1. Treat these jobs as capability-layer defaults, not Hermes base-layer infrastructure.
2. Any cron change that affects user-visible behavior should also update `manifests/cron.json` and `CHANGELOG.md`.
3. Runtime update workflows should report when a new cron version requires reload or manual review.
4. Public distribution must not include personal chat ids, last-run state, timestamps, or other user-specific runtime metadata.
