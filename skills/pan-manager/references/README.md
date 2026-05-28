# Pan Manager References

`SKILL.md` 只保留入口规则和高频决策；细节都落在这里。

## Active

- `login-runbook.md` — 四盘登录、重置、验证流程
- `telegram-media-timeout.md` — Telegram 发图超时与排障
- `telegram-media-fallback.md` — `MEDIA:` 与 `curl sendDocument` 的取舍
- `host-first-pan-cli.md` — 宿主机路径与 Docker 路径边界
- `file-cleanup-policy.md` — 转存后整理和归位规范
- `films-search-pipeline.md` — `films-search -> pan-manager` 接口与执行链
- `seedhub-pan-pitfalls.md` — SeedHub 网盘资源的标题欺诈、失效链等问题
- `seedhub-qr-decoding.md` — base64 二维码解码规则
- `seedhub-qr-extraction.md` — 二维码提取后的禁止死循环规则
- `pikpak-headless-oauth.md` — PikPak headless OAuth 为何不稳定
- `system-audit-checklist.md` — 宿主机网盘系统快速审计
- `115-login-pitfalls.md` — 115 登录脚本、TTL、cookie 抓取的当前坑位

## Historical

这些文件保留给排障回溯，不再作为当前主流程说明：

- `archive/bare-metal-login-recipe.md`
- `archive/evaluation-2026-05-17.md`
- `archive/quark-qr-api.md`
