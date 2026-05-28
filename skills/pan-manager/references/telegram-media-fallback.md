# Telegram 媒体发送通道状态

**最后更新：2026-05-25**

## 实测结论（2026-05-25）

在 2026-05-25 的夸克登录流程中测试了四条通道：

| 方法 | 状态 | 详情 |
|------|------|------|
| `MEDIA:/path` 响应体 | ❓ 未确认 | 写在响应体里，用户回复"？" |
| `send_message` + MEDIA | ❌ 超时 | "Timed out" |
| curl sendDocument (bot 8141641246:*) | ❌ 401 | getMe 也 401，token 已过期 |
| clawchat_upload_media_file | ❌ Connection refused | 服务未运行 |

## 影响

- 所有网盘扫码登录均被阻塞（夸克/百度/115 依赖二维码发送）
- 二维码能正常生成（Playwright headless 截屏，~13KB PNG）
- 登录脚本轮询 cookie 逻辑正常，超时 3 分钟

## 恢复路线

获取新的有效 Telegram bot token，重新测试 curl sendDocument。