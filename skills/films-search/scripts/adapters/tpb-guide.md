# The Pirate Bay (TPB) 页面结构指南

## 基本信息

- **ID**: tpb-movie-tv
- **分类**: movie_tv, anime
- **能力**: download (magnet)
- **代理**: 必须
- **语言**: 仅英文（中文需翻译）

## 搜索 URL

```
https://thepiratebay.org/search.php?q={english_query}&cat=0
```

## 中文标题翻译

搜索前必须将中文翻译成英文：

1. 查 `data/title-mappings.json` 映射表
2. 部分替换：如"黑袍纠察队第五季" → "The Boys Season 5"
3. 无映射时保留原样（可能无结果）

## 页面结构

### 搜索结果

结果在 `li.list-entry` 中：

```html
<li class="list-entry">
  <span class="list-item item-name item-title">
    <a href="/description/...">Title Here</a>
  </span>
  <span class="list-item item-size">2.1 GiB</span>
  <span class="list-item item-seed">1247</span>
  <span class="list-item item-leech">89</span>
  <a href="magnet:?xt=urn:btih:...">Magnet</a>
</li>
```

### 关键选择器

| 字段 | 选择器 |
|------|--------|
| 标题 | `.item-title a` |
| 大小 | `.item-size` |
| 做种 | `.item-seed` |
| 下载 | `.item-leech` |
| 磁力 | `a[href^="magnet:"]` |
| 分类 | `.item-type` |

## Agent 操作步骤

1. 翻译查询为英文（查映射表）
2. `browser_navigate` → `https://thepiratebay.org/search.php?q=The+Boys&cat=0`
3. `browser_snapshot` → 查看 li.list-entry
4. 提取每个条目的：
   - `.item-title a` 文本（标题）
   - `a[href^="magnet:"]` href（磁力）
   - `.item-size` 文本（大小）
   - `.item-seed` 文本（做种数）

## 结果示例

```json
{
  "title": "The Boys S05E01 1080p WEB-DL",
  "magnet": "magnet:?xt=urn:btih:ABC123...",
  "size": "2.1 GiB",
  "seeders": 1247,
  "leechers": 89,
  "category": "Video > HD - TV shows"
}
```

## 注意事项

- 必须代理访问，国内直接连不上
- 做种数是关键指标，0 做种 = 无法下载
- 标题含质量信息（1080p/720p/WEB-DL/BluRay）
- 偶尔返回假条目（标题正常但磁力无效），需验证 info hash
