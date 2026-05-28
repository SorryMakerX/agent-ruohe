# Magnet Extraction Fallback

When Playwright adapters crash or return incomplete results, use direct HTTP extraction as a fallback.

## BTbird Direct Extraction

```bash
# Extract all magnet links from BTbird search results
curl -s -L "https://btbird221101.link/search?words=QUERY" \
  -H "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36" \
  | grep -oP 'magnet:\?xt=urn:btih:[A-F0-9]+[^"\'\s<>]+'
```

**Find 4K resources by size:**
```bash
# Extract magnets with size > 10GB (likely 4K)
curl -s -L "https://btbird221101.link/search?words=QUERY+4K" \
  -H "User-Agent: Mozilla/5.0" \
  | grep -oP 'magnet:\?xt=urn:btih:[A-F0-9]+[^"\'\s<>]+'
```

**Extract from HTML around a specific size marker:**
```bash
# Find 15GB resources
curl -s -L "https://btbird221101.link/search?words=QUERY" \
  | grep -B5 -A5 '15GB' \
  | grep -oP 'magnet:\?xt=urn:btih:[A-F0-9]+[^"\'\s<>]+'
```

## TPB Direct Extraction (via Proxy)

```bash
# Requires proxy for access
curl -s -x http://127.0.0.1:7890 -L "https://thepiratebay.org/search.php?q=QUERY&cat=0" \
  | grep -oP 'magnet:\?xt=urn:btih:[a-f0-9]{40}'
```

## When to Use Fallback

| Scenario | Action |
|----------|--------|
| Playwright crashes mid-search | Immediately switch to curl fallback |
| 0 results but site loads fine | DOM selectors may be wrong; use curl to verify content exists |
| Timeout on every search | Site may block Playwright; curl with real User-Agent may work |
| Need specific quality (4K) | curl + grep for size markers is faster than parsing full DOM |

## Python Fallback (for complex parsing)

```python
import subprocess, re

result = subprocess.run([
    'curl', '-s', '-L',
    'https://btbird221101.link/search?words=QUERY',
    '-H', 'User-Agent: Mozilla/5.0'
], capture_output=True, text=True)

html = result.stdout
# Find magnets near size markers
idx = html.find('15GB')
snippet = html[max(0, idx-500):idx+500]
magnets = re.findall(r'magnet:\?xt=urn:btih:[A-F0-9]+[^"\'\s<>]+', snippet)
print(magnets)
```
