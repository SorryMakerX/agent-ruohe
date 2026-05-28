# 百度 & 夸克链路深度评估

日期：2026-05-17

## 评估结果

| 维度 | 百度 | 夸克 | 说明 |
|------|------|------|------|
| 登录 — 已登录检测 | ⚠️ **已修复** | ✅ 稳 | 百度改用 `who` 替代 `login` 验证，避免过期时交互卡死 |
| 登录 — 二维码获取 | ⚠️ selector 硬编码 | ⚠️ selector 硬编码 | `img.tang-pass-qrcode-img` / `.qrcode-display canvas`，改版即挂 |
| 登录 — Cookie 轮询 | ✅ | ✅ | 180s 超时，满足需求 |
| 登录 — Cookie 持久化 | ✅ config.json | ✅ .env + cookies.json | |
| 转存 — 目标目录 | ❌ 不支持 | ✅ share-save [dest] | 百度无 --save-dir，文件落根目录 |
| 转存 — 错误处理 | ❌ 只看 returncode | ❌ 只看 returncode | 不解析错误信息，无法区分过期/满/失效 |
| 转存 — 重试 | ❌ 无 | ❌ 无 | |
| 目录管理 | ✅ ls/mkdir/mv/rm | ✅ list/create/move/delete | |
| 空间检查 | ❌ 无 | ❌ 无 | 转存前不检查 quota |
| 过期监控 | ✅ cron 每日 who | ✅ cron 每日 kuake user | 只在真正过期时标记，从未登录不吵 |
| stoken 缺失提醒 | ❌ 无 | N/A | 百度缺 stoken 部分功能不可用但不报 |

## 关键发现

### 1. 百度转存不支持 --save-dir（致命）
`BaiduPCS-Go transfer <url> [passcode]` 只有两个参数，无 `--save-dir`。pan-transfer 传了 dest 被静默忽略，文件全堆根目录。需转存后 `BaiduPCS-Go mv` 归类。

### 2. 登录验证改用 who（已修复）
原 `check_logged_in()` 用 `BaiduPCS-Go login -bduss=xxx` 验证。BDUSS 过期时可能弹出交互式密码提示，subprocess 卡死。已改为先 `who`（只读）再 fallback `login`。

### 3. 登录脚本 selector 脆弱
- 百度：`img.tang-pass-qrcode-img`、`text=去登录`、`.login-btn`
- 夸克：`.qrcode-display canvas`、`.scan-area canvas`
两端页面改版即挂，需加 fallback selector 或截图兜底。

### 4. 错误处理粗糙
pan-transfer 只检查 returncode ≠ 0，不解析 stderr/stdout。转存失败时无法区分：
- Cookie 过期 → 应提示重新登录
- 链接失效 → 应提示资源不可用
- 空间不足 → 应提示清理空间
- 网络超时 → 应重试

### 5. 无空间感知
`BaiduPCS-Go quota` 和 `kuake user`（返回含 quota 字段）都支持查容量，但转存前未调用。

## 优化路径（按优先级）

1. **百度转存归类**：转存后自动 `mv` 到目标目录，或先 `cd` 再 `transfer`
2. **错误信息解析**：增强 pan-transfer 的 stdout/stderr 解析，区分错误类型
3. **目录初始化**：首次使用时自动建 `/电影` `/剧集` `/动漫` 目录
4. **selector 容错**：登录脚本加 fallback selector，或整页截图兜底
5. **空间预检**：转存前 `quota`/`user` 查剩余空间，不足时警告
