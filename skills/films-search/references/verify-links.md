# URL Verification Protocol

**Rule: If a link is not extracted from the current page in real-time, it must not be shared with the user.**

## Why This Matters

Website detail pages use opaque IDs that can change at any time. Fabricating URLs from memory or pattern assumptions produces broken links, wasting user time and eroding trust.

## Verification Methods (in order of reliability)

### Method 1: Browser Address Bar (Most Reliable)
When you have navigated to the target page via Playwright/browser tools:

```javascript
// Execute in browser console
window.location.href
```

This returns the canonical URL including any redirects that occurred.

### Method 2: DOM Link Extraction
When you need the URL of a search result before clicking it:

```javascript
// Extract href from the actual <a> element
const link = document.querySelector('a[href*="voddetail"]');
console.log(link.href);
```

### Method 3: HTTP Response Inspection
When using curl or fetch:

```bash
curl -s -I "https://example.com/search?q=query" | grep -i location
```

Follow any redirects and use the final URL.

## Prohibited Practices

| Practice | Why It's Wrong | Example |
|----------|---------------|---------|
| Memory-based URL construction | IDs change, patterns break | `voddetail/70605.html` (wrong) vs `voddetail/573422.html` (correct) |
| Copying links from previous sessions | Pages may have moved or been deleted | — |
| Assuming sequential IDs | Not guaranteed | `70605` + 1 ≠ `70606` |
| Pattern inference without verification | URL schemes change without notice | — |

## Workflow Integration

Before sending any link to the user, run this mental check:

```
Did I just read this URL from the current page?
    ├── YES → Share it
    └── NO  → Navigate to the page, extract the URL, then share it
```

## Session Example

**Error (what NOT to do):**
```
User: "飞驰人生在哪里看"
AI: [clicks through to detail page, sees playback lines]
    "https://www.555dy1.com/voddetail/70605.html"  ← FABRICATED FROM MEMORY
```

**Correct:**
```
User: "飞驰人生在哪里看"
AI: [clicks through to detail page, sees playback lines]
    [runs window.location.href] → "https://www.555dy1.com/voddetail/573422.html"
    "https://www.555dy1.com/voddetail/573422.html"  ← EXTRACTED FROM PAGE
```

## Related

- Main skill: `films-search`
- Cross-reference: `references/magnet-extraction-fallback.md` for磁力 link verification
