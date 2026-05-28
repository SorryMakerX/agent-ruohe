# BTbird 页面结构指南

## 基本信息

- **ID**: btbird-adult
- **分类**: adult, movie_tv
- **能力**: download (magnet), pan (PikPak)
- **代理**: **禁止**（直连）
- **语言**: 中文/日文

## 搜索 URL

```
https://btbird221101.link/search?words={query}
```

## 页面结构

### 重要：Nuxt.js SPA

页面内容由 JavaScript 动态渲染，**必须等待 15s 以上**！

### 搜索结果

JS 渲染后的结构（不可直接用初始 HTML）：

```javascript
// 等待渲染后，查找结果元素
const results = document.querySelectorAll('.search-result-item, .result-item, [class*="result"]');
```

### 详情页

点击搜索结果后进入详情页：

```javascript
// 磁力链接
document.querySelectorAll('a[href^="magnet:"]');

// PikPak 网盘链接
document.querySelectorAll('a[href*="mypikpak.com"], a[href*="keepshare.org"]');
```

## Agent 操作步骤

**注意：BTbird 是 Nuxt.js SPA，Agent 手动操作较困难，建议直接用脚本**

如需手动：

1. `browser_navigate` → `https://btbird221101.link/search?words=ABP-123`
2. **等待 15s**（关键！）
3. `browser_snapshot` → 查看渲染后的结果
4. `browser_click` → 进入第一个结果详情页
5. **等待 8s**
6. `browser_snapshot` → 提取 magnet 和 PikPak 链接

## 反检测脚本

启动浏览器时需注入：

```javascript
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
Object.defineProperty(navigator, 'plugins', { get: () => [1,2,3,4,5] });
window.chrome = { runtime: {} };
```

## 结果示例

```json
{
  "title": "ABP-123 磁力资源",
  "magnet": "magnet:?xt=urn:btih:ABC123...",
  "kind": "download"
}
```

## 注意事项

- **必须直连**，代理会被 Cloudflare 标记
- **必须等待 JS 渲染**，15s 是最低要求
- 如果标题含 "Just a moment" 或 "Checking"，说明 CF 验证中，需再等待 10s
- 结果标题可能不全，磁力链接为主要输出
- PikPak 链接支持云端播放
