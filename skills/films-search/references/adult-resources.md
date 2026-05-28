# Adult Resources

## Sources

| Source | Priority | Capabilities | Proxy |
|--------|----------|--------------|-------|
| MissAV | 12 | ▶️ stream | ✅ Required |
| BTbird | 15 | 🧲 download | ❌ Direct only |

## MissAV — Online Streaming

### Current Runtime Notes
1. Active runtime path is the `missav-adult-playwright` adapter.
2. Registry currently uses `https://missav.com/ja/search?q={query}`.
3. Proxy is still required for MissAV access in this environment.

### Scrape Targets

| Keyword | URL Path | Content |
|---------|----------|---------|
| 本周最热 / 这周最热 | `/dm169/ja/weekly-hot` | Top videos this week |
| 今日最热 | `/dm291/ja/today-hot` | Top videos today |
| 本月最热 | `/dm263/ja/monthly-hot` | Top videos this month |
| 排行榜 / 热门女优 | `/ja/actresses/ranking` | Actress ranking |
| 最新 / 新作 | `/dm515/ja/new` | New releases |
| 无修正 / 无码 | `/dm741/ja/uncensored-leak` | Uncensored leaks |

### Direct Links

| Query Type | URL Pattern | Example |
|-----------|-------------|---------|
| 番号 | `https://missav.com/ja/{CODE}` | `https://missav.com/ja/SSIS-100` |
| 女优名 / 关键词 | `https://missav.com/ja/search?q={QUERY}` | `https://missav.com/ja/search?q=三上悠亜` |

### Code Pattern
```javascript
/^[A-Z]{2,6}-\d{2,5}$/i  // SSIS-100, IPX-123, MIDE-999
```

## BTbird — Download

| Form | URL Type |
|------|----------|
| 🧲 Magnet | `magnet:?xt=urn:btih:...` |

**URL parameter**: `words=` (NOT `q=`)

## Proxy Rules

| Source | Proxy | Reason |
|--------|-------|--------|
| MissAV | ✅ Required | Direct = ERR_CONNECTION_RESET |
| BTbird | ❌ Direct only | Avoid CF block |

## Testing

```bash
# MissAV stream
node search.js "SSIS-100" adult --cap=stream --format=human
node search.js "本周最热" adult --cap=stream --format=human

# BTbird download
node search.js "SSIS-100" adult --cap=download --format=human

## Troubleshooting

- **MissAV empty**: Check proxy is active
- **BTbird empty**: Check `words=` param, no proxy, wait 15-20s
- **CF loop on MissAV**: Normal. Wait 3-5s in browser, page auto-redirects.
