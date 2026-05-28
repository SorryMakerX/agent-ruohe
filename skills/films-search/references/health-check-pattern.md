# Health Check & Self-Healing

## CRITICAL: Agent Must Actually Test

**Do NOT trust `sources.json` health status alone.** It may be stale. Every health pass must perform a fresh check against each source's current `health.checkUrl`, using the source's declared `health.checkType`.

## Cron Job Configuration

**Job ID:** `243edeffe027`
**Schedule:** `0 0 * * 0` (weekly on Sunday at 00:00)
**Mode:** LLM-driven (`no_agent=false`)

## Health Check Strategy

### Direct → Proxy Fallback

Each source should be checked according to its registry metadata:
1. Use `health.checkType` to decide whether the check is `fetch` or `playwright`
2. Use `health.checkUrl` as the probe target
3. Retry within the source's configured threshold before marking degraded

```bash
# Direct check
curl -s -o /dev/null -w "%{http_code}" --max-time 10 -L "https://site.com/"

# Proxy fallback
curl -s -o /dev/null -w "%{http_code}" --max-time 10 -L -x http://127.0.0.1:7890 "https://site.com/"
```

### Source Status Classification

| Status | HTTP Code | Action |
|--------|-----------|--------|
| ✅ Healthy | 200, 301, 302 | None |
| ⚠️ Degraded | Timeout, 5xx | Retry next check; investigate domain / proxy / anti-bot |
| ❌ Disabled | Manual decision | Do not assume the scripts auto-disable the source |

## Self-Healing Flow

When a source is detected as DOWN:

1. **Search for new domain** — Use web_search to find "site name 最新地址 2026"
2. **Verify candidates** — Use browser_navigate to test each candidate domain
3. **Update config** — Edit `registry/sources.json` with new URLs
4. **Re-verify** — Run health check again to confirm fix
5. **Report** — If auto-heal succeeds, silent; if fails, report to user

## Proxy Requirements by Source

| Source | Requires Proxy | Reason |
|--------|---------------|--------|
| LIBVIO | ❌ No | Domestic site, direct access |
| 555电影 | ❌ No | Browser works direct; curl may still false-fail due anti-bot |
| The Pirate Bay | ✅ Yes | Blocked in most regions |
| BTbird | ❌ No | Direct works; proxy may trigger CF |
| SeedHub | ❌ No | seedhub.pro has clean DNS; proxy triggers stricter CF challenge |
| 蜜柑计划 | ✅ Yes | Geo-blocked |
| MissAV | ✅ Yes | Geo-blocked + CF protection |

## Manual Health Check

```bash
# Quick check all sources
cd ~/.hermes/skills/films-search
for url in \
  "https://www.libvio.run/" \
  "https://www.555dy1.com/" \
  "https://btbird221101.link/" \
  "https://www.seedhub.pro/"; do
  echo -n "$url: "
  curl -s -o /dev/null -w "%{http_code}\n" --max-time 10 -L "$url"
done

# Proxy-required sources
for url in \
  "https://thepiratebay.org/" \
  "https://mikanani.me/" \
  "https://missav.com/ja"; do
  echo -n "$url: "
  curl -s -o /dev/null -w "%{http_code}\n" --max-time 10 -L -x http://127.0.0.1:7890 "$url"
done
```

## Known Failure Patterns

| Pattern | Cause | Fix |
|---------|-------|-----|
| 000 timeout (direct), OK via proxy | DNS poisoning / regional block | Switch to canonical domain; verify before editing registry |
| 000 timeout | DNS blocked / domain dead | Search for new domain |
| 403 Forbidden | Cloudflare / WAF | Use Playwright instead of curl; or find mirror |
| 302 redirect loop | Domain hijacked | Verify redirect target |
| SSL error | Certificate expired | Try http:// or find new domain |

## Reporting Schedule

- Active cron cadence is weekly.
- Report only when maintenance cannot safely self-resolve.
