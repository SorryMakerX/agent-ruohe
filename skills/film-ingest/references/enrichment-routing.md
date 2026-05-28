# Enrichment Routing

This document records the legacy `search_all()` auto-routing behavior for reference. New flows must use agent-driven survey + explicit source selection instead.

## Legacy Auto-Routing (DEPRECATED)

`review_pool/__init__.py` 的 `search_all()` 曾负责跨源富集路由。以下记录其行为，供理解旧数据用。

```
douban_id 已提供
  → douban.fetch_by_id() 拉主源数据
  → douban.search() 取 country 字段
  → 按国家分流：
      - 欧美 (_is_western) + _should_try_tvmaze → 尝试 TVMaze
      - 日本 (_is_japanese) → 尝试 Bangumi
      - 国产 (_is_chinese) → 仅豆瓣
  → build_result(primary=豆瓣, secondary=[TVMaze|Bangumi])
```

## 已知陷阱（已通过 agent-driven 路径规避）

### 陷阱 1：_should_try_tvmaze 门禁太窄

```python
def _should_try_tvmaze(title: str, eng: str = '') -> bool:
    return bool(eng) or _has_episode_hint(title)
```

当 `enrich_promoted_films()` 未传 `eng` 时，"老友记"没有分集提示词 → `_should_try_tvmaze`=False → TVMaze 被跳，即使 `_is_western(country)=True`。

### 陷阱 2：tvmaze.search() 精确匹配冲突

`tvmaze.search("Friends")` 要求 `len(exact_candidates) == 1`。但有三个节目叫 "Friends"（美版 1994、韩版 2017、日版 2017）→ 返回 None，无任何提示。

### 陷阱 3：tvmaze.search() 不支持中文

`tvmaze.search("老友记")` → None。即使 country 路由命中，仍需英文名才能搜 TVMaze。

## 当前方案：Agent-Driven Survey + Explicit Selection

以上三个陷阱的共同点是：脚本替 agent 做了模糊判断。修复方案不是加更多脚本逻辑（如年份匹配、英文名提取），而是把判断权还给 agent。

流程：
1. `--action survey --film-ids <ids>` → 返回三源原始候选（含多个同名 TVMaze 条目及年份）
2. Agent 探查年份、语言、国家，选择匹配的 source ID
3. `--action enrich --source-selections <file>` → 按 agent 指定的 ID 精确 fetch

`search_all()` 仍保留向后兼容，但仅当 `tvmaze_id`/`bangumi_id` 显式传入时才使用副源。不再做自动搜索。

## 已验证案例

- **Friends（老友记）**: douban ID=1393859, country=美国, TVMaze ID=431, 10季236集
- **黑镜 (Black Mirror)**: douban ID 未知, country=英国, TVMaze ID=300, 需要 agent 根据年份筛选
