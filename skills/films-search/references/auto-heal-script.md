# Domain Change Detection

**Trigger:** Manual maintenance process; not an active cron entrypoint
**Backups:** `~/.hermes/cron/backups/sources-YYYYMMDD-HHMMSS.json`

## What It Does

When a source fails health checks, the maintenance flow is:
1. Searching DuckDuckGo for `<site_name> 最新地址` or `<site_name> 最新域名`
2. Parsing the search results for candidate URLs
3. Testing each candidate with curl
4. Updating `registry/sources.json` if a working domain is found
5. Backing up the old config before modification

## Current Limitations

Known issues with naive domain hunting:

| Issue | Symptom | Workaround |
|-------|---------|------------|
| DuckDuckGo lite timeout | "No new domain candidates found" even when domains exist | Increase `--max-time` in curl, or switch to Bing/Google |
| Parsing logic too strict | Misses valid domains in search results | Relax regex or add more keyword combinations |
| Detection inconsistency | Health-check says OK but auto-heal says DOWN | Scripts use slightly different curl flags — align them |
| Broad domain replacement | `sed` may rewrite more than intended | Review diff after any auto-heal run |

## Manual Domain Search

If the current source domain appears stale, search manually:

```bash
# DuckDuckGo
curl -s "https://html.duckduckgo.com/html/?q=蜜柑计划+最新地址" \
  -H "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)"

# Bing (requires proxy for some regions)
curl -s "https://www.bing.com/search?q=missav+new+domain" \
  -x http://127.0.0.1:7890

# Google (may require solving challenges)
curl -s "https://www.google.com/search?q=libvio+new+domain+2026"
```

Then verify candidates:
```bash
curl -s -o /dev/null -w "%{http_code}" --max-time 15 https://candidate-domain.com/
```

## Updating Config Manually

```bash
# Backup first
cp ~/.hermes/skills/films-search/registry/sources.json \
   ~/.hermes/cron/backups/sources-$(date +%Y%m%d-%H%M%S).json

# Edit
code ~/.hermes/skills/films-search/registry/sources.json

# Verify JSON is valid
node -e "JSON.parse(require('fs').readFileSync('registry/sources.json'))"
```

## Sources That Change Domains Frequently

| Source | Typical Change Frequency | Where to Find New Domains |
|--------|-------------------------|---------------------------|
| 蜜柑计划 | Every 3-6 months | Official Telegram, anime forums |
| MissAV | Every 1-3 months | Reddit r/MissAV, adult forums |
| LIBVIO | Rare (stable since 2025) | — |
| 555电影 | Rare | — |

## Related

- Main skill: `films-search`
- Health check reference: `references/health-check-pattern.md`

## Current Runtime Domains

- SeedHub: `https://www.seedhub.pro/`
- MissAV: `https://missav.com/ja`
