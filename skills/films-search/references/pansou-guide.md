# PanSou Direct API Guide

Canonical PanSou path for `films-search` pan queries.

## Role

- Source id: `pansou-movie-tv`
- Adapter id: `pansou-direct`
- Capability: `pan`
- Priority: highest for pan queries
- Transport: `curl-first` direct API

## Endpoint

```text
https://so.252035.xyz/api/search
```

Required query pattern:

```text
?kw=<query>&res=merge&src=tg
```

Fallback scope:

```text
?kw=<query>&res=merge&src=all
```

## Rules

1. Use `kw`, not `q`.
2. Keep `res=merge`.
3. Query `src=tg` first.
4. Only fall back to `src=all` if `tg` is empty or failed.
5. Filter target netdisk brand client-side after normalizing `merged_by_type`.
6. Do not reintroduce Playwright for this source unless the API path dies.

## Normalization

PanSou results are normalized into runtime pan objects with:

- `kind: "pan"`
- `linkType: "pan"`
- `panType`
- `pan`
- `extractCode`

This makes the result shape compatible with downstream `pan-manager` handling.

## Verification

```bash
curl -sS "https://so.252035.xyz/api/search?kw=黑袍纠察队&res=merge&src=tg"
```

```bash
node -e "const { PansouDirectAdapter } = require('./skills/films-search/scripts/adapters/pansou-direct-adapter'); const adapter = new PansouDirectAdapter({ id: 'pansou-movie-tv', label: 'PanSou', adapter: { id: 'pansou-direct' } }); adapter.search({ query: '黑袍纠察队', options: { targetPan: 'quark' } }).then(r => console.log(r.status, r.results.length));"
```
