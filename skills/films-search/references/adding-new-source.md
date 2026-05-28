# Adding a New Source

Runtime checklist for adding a new resource site to `films-search`.

## Prerequisites

- Playwright + Chromium installed (`npx playwright --version`)
- Proxy running on `127.0.0.1:7890` (Mihomo/Clash)
- Understand the 3 resource kinds: `stream` (在线播放), `download` (磁力), `pan` (网盘)

---

## Step 1: Probe the Site

Probe the real site structure before writing code.

```bash
# 1. Check accessibility
agent-browser open "https://新站.com/search?q=测试"
agent-browser snapshot -i

# 2. Check if proxy is needed
agent-browser --proxy "http://127.0.0.1:7890" open "https://新站.com/search?q=测试"

# 3. Inspect DOM structure
agent-browser eval 'document.querySelectorAll(".result-item").length'
agent-browser eval 'document.querySelector(".result-item a").href'
agent-browser eval 'document.querySelector(".result-item .title").textContent'
```

**Answer these:**
- [ ] What CSS selector identifies each search result? (e.g. `.result-item`, `li`, `.card`)
- [ ] What kind of resource? `stream` (playback page), `download` (magnet), or `pan` (baidu/quark link)?
- [ ] Proxy required? (test with and without)
- [ ] Any Cloudflare/DDoS protection that needs extra wait time?

---

## Step 2: Write the Core Adapter

Create `scripts/adapters/<name>-playwright.js`.

Use `BaseAdapter.launchPage()` rather than writing raw browser launch logic.

**Template:**

```js
/**
 * <Site Name> Playwright Adapter
 * URL: <search URL pattern>
 * Kinds: stream | download | pan
 * Proxy: yes | no
 */

const { BaseAdapter } = require('./base-adapter');

async function <name>PlaywrightAdapter(query, options = {}) {
  const { maxResults = 5 } = options;

  console.log(`[<Name>-PW] 搜索: ${query}`);

  let browser;
  try {
    const { page, browser: br } = await BaseAdapter.launchPage(searchUrl, {
      waitMs: 3000,
      timeout: 30000
    });
    const searchUrl = `https://<site>.com/search?q=${encodeURIComponent(query)}`;
    browser = br;

    console.log(`[<Name>-PW] 访问: ${searchUrl}`);

    // STEP: Extract results — customize this per site
    const results = await page.$$eval('<CSS_SELECTOR>', (items, max) =>
      items.slice(0, max).map(item => {
        const titleEl = item.querySelector('<title_selector>');
        const linkEl = item.querySelector('a[href]');
        return {
          title: titleEl?.textContent?.trim() || '',
          url: linkEl?.href || ''
        };
      })
    , maxResults);

    console.log(`[<Name>-PW] 提取到 ${results.length} 条结果`);

    await browser.close();

    // Normalize to standard format
    return results.map(r => ({
      title: r.title,
      category: 'movie_tv',
      kind: '<stream|download|pan>',     // pick one
      linkType: '<stream|magnet|pan>',   // pick one
      url: r.url,
      quality: detectQuality(r.title),
      source: '<Site Label>',
      sourceTier: 'registry',
      confidence: 0.9,
      note: '<usage hint>'
    }));

  } catch (error) {
    if (browser) await browser.close().catch(() => {});
    console.error(`[<Name>-PW] 错误: ${error.message}`);
    throw error;
  }
}

function detectQuality(title) {
  const t = title.toLowerCase();
  if (t.includes('4k') || t.includes('2160p')) return '4K';
  if (t.includes('1080p')) return '1080P';
  if (t.includes('720p')) return '720P';
  return 'HD';
}

module.exports = { <name>PlaywrightAdapter };
```

**Ground rules:**
- Function name: `camelCase` + `PlaywrightAdapter`
- Export: `module.exports = { <name>PlaywrightAdapter }`
- Always `browser.close()` in both success and catch paths
- Extract selectors from the actual page, never guess class names
- If the site has Cloudflare or lazy rendering, tune `waitMs` / timeout in `BaseAdapter.launchPage()`.
- Do not hardcode proxy logic in individual adapters; `BaseAdapter.launchPage()` already handles direct-first / proxy-fallback.

---

## Step 3: Write the Adapter Wrapper

Create `scripts/adapters/<name>-playwright-adapter.js`.

```js
"use strict";

const { BaseAdapter } = require("./base-adapter");
const { <name>PlaywrightAdapter } = require("./<name>-playwright");

class <Name>PlaywrightAdapter extends BaseAdapter {
  constructor(source) {
    super(source);
  }

  async search({ query, options = {} }) {
    try {
      const category = options.category || 'movie_tv';
      const results = await <name>PlaywrightAdapter(query, options);
      
      return {
        status: results.length > 0 ? 'success' : 'no_results',
        results,
        source: this.source.label,
        adapter: this.source.adapter.id
      };
    } catch (err) {
      console.error(`[<Name>Adapter] Error: ${err.message}`);
      return { status: 'error', error: err.message, results: [] };
    }
  }

  describe() {
    return {
      ...super.describe(),
      adapterType: '<name>-playwright',
      capabilities: ['<stream|download|pan>'],
      notes: '<brief description>'
    };
  }
}

module.exports = { <Name>PlaywrightAdapter };
```

---

## Step 4: Register in Adapter Loader

In `scripts/adapter-loader.js`:

1. Add require at top:
```js
const { <Name>PlaywrightAdapter } = require("./adapters/<name>-playwright-adapter");
```

2. Add entry to `ADAPTERS` map:
```js
"<name>-playwright": <Name>PlaywrightAdapter,
```

---

## Step 5: Add to sources.json

Add a new entry in the `sources` array of `registry/sources.json`.

```json
{
  "id": "<name>-movie-tv",
  "label": "<Site Display Name>",
  "enabled": true,
  "priority": <next available number>,
  "tier": 1,
  "mode": "public",
  "capabilities": ["<stream|download|pan>"],
  "supportedCategories": ["movie_tv", "anime"],
  "adapter": {
    "id": "<name>-playwright",
    "kind": "fixed-source"
  },
  "retrieval": {
    "preferredTool": "playwright",
    "searchUrlTemplate": "https://<site>.com/search?q={query}"
  },
  "health": {
    "checkType": "playwright",
    "checkUrl": "https://<site>.com/",
    "maxRetries": 3,
    "degradeThreshold": 2,
    "disableThreshold": 3
  },
  "auth": {
    "required": false,
    "sessionKey": null
  },
  "notes": "<one-line description of what this source provides>"
}
```

**Priority guidelines:**
- 1-10: primary sources, fastest/most reliable
- 11-20: good secondary sources
- 21-30: slower but useful
- 31+: backup only

---

## Step 6: Verify

```bash
# Test directly (bypass orchestration)
node -e "
  const { <name>PlaywrightAdapter } = require('./scripts/adapters/<name>-playwright');
  <name>PlaywrightAdapter('测试').then(r => console.log(JSON.stringify(r, null, 2)));
"

# Test through orchestration
node search.js "测试片名" movie_tv --cap=stream --format=json 2>&1 | python3 -c "
import sys,json
for line in sys.stdin:
    if line.startswith('[') or line.startswith('{'):
        d=json.loads(line)
        print(f'{d[\"count\"]} results from {d[\"sources\"]}')
        for r in d['results'][:3]:
            print(f'  {r[\"title\"][:60]}')
"
```

Also verify:

- the adapter is registered in `scripts/adapter-loader.js`
- `node --test tests/*.test.js` still passes
- returned items use the correct `kind` for the requested capability

**Pass criteria:**
- [ ] Returns results for valid query
- [ ] Returns `[]` (not crash) for nonsense query
- [ ] Results have correct `kind` and `source` fields
- [ ] URL links are real (copied from `page.evaluate('el.href')`, not fabricated)
- [ ] Total time < 15s under normal network

---

## No Changes Needed in search.js

`search.js` is generic. It reads `sources.json`, filters by `category` + `capabilities`, instantiates adapters via `adapter-loader`, and runs them in parallel. A new source registered through steps 1-5 is automatically picked up.

---

## File Checklist

After adding a source, these files should exist:

```
scripts/adapters/<name>-playwright.js           ← core scraper
scripts/adapters/<name>-playwright-adapter.js    ← wrapper class
scripts/adapter-loader.js                        ← 2 lines added
registry/sources.json                            ← 1 entry added
```

That's it. `search.js` and `SKILL.md` are auto-discovering.
