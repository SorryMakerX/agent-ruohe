---
name: films-search
description: Use when the user wants film, TV, anime, or adult resources via stream, download, or pan links.
version: 5.0.0
author: Ruohe
license: MIT
metadata:
  hermes:
    tags: [media, resource-search, streaming, torrent, pan]
    related_skills: [pan-manager, film-memory, film-ingest]
---

# Films Search

`films-search` 是**片源搜索技能**。

它负责的是：

**根据用户要的资源形态，调用当前有效源站，返回可操作的搜索结果。**

它不负责剧情回答，不负责 canonical 入库，也不负责网盘转存执行。

## What It Owns

- 资源形态判断：`stream` / `download` / `pan`
- 分类选择：`movie_tv` / `anime` / `adult`
- 调用 `search.js` 走当前源站优先级
- 对搜索结果做最基本的真实性约束
- 把 pan 结果交给 `pan-manager` 继续处理

## Supported Scope

只支持三类内容：

- `movie_tv`：电影、剧集、纪录片
- `anime`：番剧、动画、剧场版
- `adult`：成人资源

游戏、软件、电子书、漫画不归这个技能。

## When To Use

在这些场景使用：

- 用户问“这部能不能在线看”
- 用户要磁力、种子、下载链接
- 用户要夸克 / 百度 / UC / PikPak 一类网盘资源
- 用户要找成人资源站或番号资源

不要在这些场景使用：

- 用户问剧情、季集内容、角色动机
- 用户要记录在追、同步更新、入库
- 用户已经拿到 pan 链接，只差转存/离线

## Operating Contract

### 1. 先判断资源形态

只有在用户表达不清时才追问。

- 明确说“在线看 / 直接看 / 浏览器看” → `stream`
- 明确说“磁力 / 下载 / 种子” → `download`
- 明确说“网盘 / 转存 / 百度 / 夸克 / PikPak” → `pan`
- 只说“我想看 X” → 追问要哪种形态

不要一次把三种形态都端给用户，除非用户明确要全给。

### 2. 再判断分类

- 动漫、番剧、剧场版 → `anime`
- 女优、番号、AV → `adult`
- 其他默认 `movie_tv`

## Runtime Entry Point

主入口是：

```bash
cd ~/.hermes/skills/films-search
node search.js "<query>" [movie_tv|anime|adult] --cap=download|pan|stream --format=json
```

例子：

```bash
node search.js "黑袍纠察队" movie_tv --cap=stream --format=json
node search.js "鬼灭之刃" anime --cap=download --format=json
node search.js "吞噬星空" anime --cap=pan --pantype=quark --format=json
```

`search.js` 的真实行为是：

- 从 `registry/sources.json` 读取源站
- 按 `enabled + supportedCategories + capabilities` 过滤
- 按 `priority` 或 `capabilityPriorities` 排序
- **顺序执行**，不是并行执行
- 某个源返回符合目标 capability 的结果后就停止向下尝试
- 单源 0 结果 / timeout / error 时才 fall through 到下一源

## Active Sources

当前有效源站以 `registry/sources.json` 为准：

- `555电影`：`stream`，`movie_tv` / `anime` 主流入口
- `PanSou`：`pan` 第一优先级，走 direct API 聚合
- `LIBVIO`：`stream` fallback，`pan` 补充源
- `SeedHub`：`pan` fallback，支持 `--pantype`
- `蜜柑计划`：`anime` 下载
- `The Pirate Bay`：`movie_tv` / `anime` 下载
- `BTbird成人`：`adult` / 部分 `movie_tv` 下载
- `MissAV`：`adult` stream

## Adapter Rules

### Browser launch

所有浏览器适配器必须走：

```js
BaseAdapter.launchPage(url, options)
```

不要在适配器里自己维护 `chromium.launch()` 代理逻辑。

### Source order

不要为了“看起来更快”手动绕过 `search.js` 优先级。

只有在你已经确认某个源站返回**假 stream**或错误链接时，才做定向人工 fallback。

### PanSou direct API

PanSou 不是浏览器抓站源，而是 direct API source。

- Endpoint：`https://so.252035.xyz/api/search`
- 参数：`kw`, `res=merge`, `src=tg|all`
- 先查 `src=tg`
- 没结果或失败时回退到 `src=all`
- 默认每个 source scope 最多重试 3 次

这是当前 `pan` 查询的第一优先级路径。

## Result Rules

### URL 真实性

- 不要凭记忆拼 URL
- 如果你手动点进详情页，分享前重新读一遍真实地址
- 对人工浏览得到的链接，以页面实际地址为准

完整规则见：`references/verify-links.md`

### Stream 结果

- `555电影` 结果通常可直接给详情页
- `LIBVIO` 有已知假 stream 风险：搜索结果看起来是 stream，但详情页可能只有 pan
- 用户明确问“能不能播 / 是什么画质”时，再做更深的播放页确认

### Pan 结果

- `PanSou` 是 `pan` 第一优先级，直接返回结构化网盘结果，通常比浏览器源更快
- `SeedHub` 支持 `--pantype=quark|baidu`
- `LIBVIO` 可作为 `pan` 补充源，但当前适配器主要返回 stream 搜索结果，可能继续 fall through 到 `SeedHub`
- 推荐或转存前，必须确认分享内容不是纯 `zip/rar/7z` 压缩包冒充视频资源

### Download 结果

- `蜜柑计划` 只适合 anime
- `TPB` 更适合英文标题和分集格式
- 中文片名在 TPB 上搜不到，不代表整体下载链路失效

## Boundaries

- 搜到 pan 链接后，转存/离线属于 `pan-manager`
- 剧情回答属于 `film-memory`
- 作品入库、candidate promotion 属于 `film-ingest`

## References

- `references/verify-links.md`
- `references/adding-new-source.md`
- `references/adult-resources.md`
- `references/health-check-pattern.md`
- `references/cron-setup.md`
- `references/auto-heal-script.md`
- `references/pansou-guide.md`

## Pitfalls

1. **Terminal --timeout 必须覆盖所有源的总耗时。** `search.js` 每个源独立超时（60s/90s）× 最多 3 次重试，按 priority fallthrough 执行。terminal timeout 设太短会一刀切杀死进程，后面源没机会跑。两个下载源至少预留 400s。
2. **把 `search.js` 当并行调度器。** 不是。它是 priority fallthrough。
3. **把 LIBVIO 搜索结果直接当真 stream。** 某些条目只有 pan，没有播放器。
4. **没看用户措辞就多问一次形态。** 用户已经说清楚时应直接搜。
5. **把压缩包 pan 资源当可直接观看资源。** 转存前先看文件格式。
6. **继续维护未接线的辅助脚本或孤儿适配器。** 以当前运行时接线为准，不以旧实验稿为准。
7. **超时源堵死后续源。** `search.js` 是顺序 fallthrough，不是并行。高优先级源超时重试会耗光整个命令 timeout，低优先级源永远轮不到。典型场景：蜜柑计划 → timeout 60s × 3 次重试 → 命令超时 → TPB 被堵死。workaround：临时禁用故障源，跑完再恢复。

```bash
# 禁用故障源（示例：蜜柑计划）
python3 -c "
import json
p='${HERMES_HOME:-$HOME/.hermes}/skills/films-search/registry/sources.json'
d=json.load(open(p))
for s in d['sources']:
    if 'mikanani' in s['id']: s['enabled'] = False
json.dump(d, open(p, 'w'), indent=2)
"
# 跑完搜索后恢复
python3 -c "
import json
p='${HERMES_HOME:-$HOME/.hermes}/skills/films-search/registry/sources.json'
d=json.load(open(p))
for s in d['sources']:
    if 'mikanani' in s['id']: s['enabled'] = True
json.dump(d, open(p, 'w'), indent=2)
"
```

```python
# 禁用
import json; p="${HERMES_HOME:-$HOME/.hermes}/skills/films-search/registry/sources.json"
d=json.load(open(p)); [s.update(enabled=False) for s in d['sources'] if 'mikanani' in s['id']]; json.dump(d,open(p,'w'),indent=2)
# 跑 search.js
# 恢复
d=json.load(open(p)); [s.update(enabled=True) for s in d['sources'] if 'mikanani' in s['id']]; json.dump(d,open(p,'w'),indent=2)
```

7. **蜜柑计划 (mikanani.me) 从本机 DNS 解析正常但 Playwright 直连和代理均超时。** 不要反复重试期望恢复——直接禁用走 TPB。
8. **search.js 的 Playwright 浏览器路径。** 本机 Playwright 浏览器安装在非默认路径 `~/.hermes/pan-cli/playwright-browsers/`，但 search.js 默认去 `~/.cache/ms-playwright/` 找。所有浏览器源（555电影、LIBVIO 等）会因 `Executable doesn't exist` 静默失败。调用 search.js 时必须设置环境变量：`PLAYWRIGHT_BROWSERS_PATH=${HERMES_HOME:-$HOME/.hermes}/pan-cli/playwright-browsers node search.js ...`。没有这个变量 → 所有 stream 源全挂 → 静默 fall through 到 0 results。

## Verification

```bash
node --check search.js
python3 -m json.tool registry/sources.json >/dev/null
node search.js "鬼灭之刃" anime --cap=download --format=json
```

如果你改了适配器或源站配置，再补做：

- 对应源站的定向 smoke test
- 确认返回结果的 `kind` 与请求的 capability 一致
- 确认没有引用已删除的历史文件
