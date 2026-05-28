# 555电影 页面结构指南

## 基本信息

- **ID**: 555dy-movie-tv
- **分类**: movie_tv, anime
- **能力**: stream
- **代理**: **禁止**（直连）
- **语言**: 中文

## 搜索 URL

```
https://www.555dy1.com/vodsearch/{query}----------1---.html
```

## 页面结构

### 搜索结果

MacCMS 模板，结果在 `.module-item` 中：

```html
<div class="module-item">
  <a class="module-card-item-poster" href="/detail/12345.html">
    <img src="..." alt="影片标题">
  </a>
  <div class="module-item-note">更新至08集</div>
</div>
```

### 关键选择器

```javascript
const items = document.querySelectorAll('.module-item');

// 每个结果
const link = item.querySelector('a.module-card-item-poster');
const img = item.querySelector('img');
const note = item.querySelector('.module-item-note');

const url = link?.href;
const title = img?.getAttribute('alt');
const remark = note?.textContent?.trim();
```

## Agent 操作步骤

1. `browser_navigate` → `https://www.555dy1.com/vodsearch/黑袍纠察队----------1---.html`
2. `browser_snapshot` → 查看 module-item 列表
3. 提取每个 item 的：
   - `a.module-card-item-poster` href（详情页 URL）
   - `img` alt（标题）
   - `.module-item-note` textContent（更新状态）

## 结果示例

```json
{
  "title": "黑袍纠察队 第五季",
  "url": "https://www.555dy1.com/detail/12345.html",
  "remark": "更新至08集",
  "kind": "stream"
}
```

## 注意事项

- **必须直连**
- MacCMS 标准模板，结构稳定
- 标题可能含 `<em>` 标签（搜索高亮），需去除
- 详情页有多个播放线路，广告较多
- 页面加载快，无需额外等待
