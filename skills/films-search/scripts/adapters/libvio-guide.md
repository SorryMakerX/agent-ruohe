# LIBVIO 页面结构指南

## 基本信息

- **ID**: libvio-movie-tv
- **分类**: movie_tv, anime
- **能力**: stream, pan
- **代理**: **禁止**（直连）
- **语言**: 中文

## 搜索 URL

```
https://www.libvio.run/search/-------------.html?wd={query}&submit=
```

## 页面结构

### 搜索结果

结果在 `<li>` 中，筛选包含 `/detail/` 链接的项：

```html
<li>
  <a href="/detail/12345.html">
    <h4>影片标题</h4>
  </a>
  <a href="/detail/12345.html">更新至第8集</a>
</li>
```

### 关键选择器

```javascript
// 过滤含 /detail/ 的 li
const items = document.querySelectorAll('li');
const results = Array.from(items).filter(li => li.innerHTML.includes('/detail/'));

// 每个结果
const headingLink = item.querySelector('h4 a, h3 a, h2 a, h1 a');
const url = headingLink?.href;
const title = headingLink?.textContent?.trim();
const status = item.querySelector('a')?.textContent?.trim(); // "更新至第X集"
```

## Agent 操作步骤

1. `browser_navigate` → `https://www.libvio.run/search/-------------.html?wd=黑袍纠察队&submit=`
2. `browser_snapshot` → 查看 li 列表
3. 筛选含 `/detail/` 的 li
4. 提取 `h4 a` 或 `h3 a` 的 href 和 text

## 结果示例

```json
{
  "title": "黑袍纠察队 第五季",
  "url": "https://www.libvio.run/detail/12345.html",
  "status": "更新至第8集",
  "kind": "stream"
}
```

## 注意事项

- **必须直连**，代理会被拦截
- 免广告，页面干净
- 搜索结果页直接展示，无需额外等待
- 进入详情页后可选择播放线路
- 部分资源附带百度网盘链接（在详情页底部）
