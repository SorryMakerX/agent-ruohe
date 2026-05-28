# 蜜柑计划 (Mikanani) 页面结构指南

## 基本信息

- **ID**: mikanani-anime
- **分类**: anime
- **能力**: download (magnet/torrent)
- **代理**: 必须 (mihomo 127.0.0.1:7890)
- **语言**: 中文原生支持

## 搜索 URL

```
https://mikanani.me/Home/Search?searchStr={query}
```

## 页面结构

### 搜索结果页

结果在 `<table>` 中，每行 `<tr>` 包含 6 个 `<td>`：

| 单元格 | 内容 |
|--------|------|
| td[0] | checkbox |
| td[1] | **标题**（含字幕组前缀，如 `[PorterRAWS]`） |
| td[2] | 文件大小 |
| td[3] | 发布日期 |
| td[4] | 操作按钮 |
| td[5] | 操作按钮 |

### 磁力链接提取

两种定位方式：

1. **a.magnet-link[data-clipboard-text]**
   ```javascript
   const magnet = element.getAttribute('data-clipboard-text');
   ```

2. **input.js-episode-select[data-magnet]**
   ```javascript
   const magnet = element.getAttribute('data-magnet');
   ```

### torrent 链接

```javascript
const torrentEl = row.querySelector('a[href*=".torrent"]');
const torrentUrl = torrentEl?.href;
```

## Agent 操作步骤

1. `browser_navigate` → `https://mikanani.me/Home/Search?searchStr=鬼灭之刃`
2. `browser_snapshot` → 查看 table 结构
3. 提取 tbody 中所有 tr
4. 对每行提取：
   - `td:nth-child(2)` 的文本内容（标题）
   - `a.magnet-link` 的 `data-clipboard-text`（磁力）
   - `td:nth-child(3)` 的文本（大小）
   - `td:nth-child(4)` 的文本（日期）

## 结果示例

```json
{
  "title": "[PorterRAWS] 鬼灭之刃 无限城篇 WEBRip 1080p",
  "magnet": "magnet:?xt=urn:btih:ABC123...",
  "size": "2.1GB",
  "date": "2026-05-18",
  "fansub": "PorterRAWS"
}
```

## 注意事项

- 页面加载快，不需要额外等待
- 中文字符直接搜索，无需编码转换
- 磁力链接可能包含 `amp;` 需要替换为 `&`
- 部分行可能没有 magnet（只有 torrent），需过滤
