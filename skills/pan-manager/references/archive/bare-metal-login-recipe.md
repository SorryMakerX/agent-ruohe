# 裸机网盘登录排障记录

## 场景

宿主机 `~/.hermes/pan-cli/` 已存在，但部分工具来自 Docker 打包线，路径或浏览器缓存可能不匹配。

## 常见问题

| 问题 | 症状 | 处理 |
|------|------|------|
| kuake wrapper 指向 Docker | 查找 `${HERMES_HOME:-$HOME/.hermes}/pan-cli` | 改回 `~/.hermes/pan-cli` 或恢复宿主机 wrapper |
| 登录入口不在 PATH | `quark-login: command not found` | 确认宿主机入口存在，不默认 symlink Docker wrapper |
| Chromium 缺失 | Playwright launch 失败 | 安装到 `~/.hermes/pan-cli/playwright-browsers` |
| PTY 杀浏览器 | `QR_READY` 后页面关闭 | 后台启动，不加 `pty=true` |
| 百度配置找不到 | pan-cli 下没有 config | 查 `~/.config/BaiduPCS-Go/pcs_config.json` |
| Telegram 图片超时 | `send_message_tool` 5 秒超时 | 按 `telegram-media-timeout.md` 选择发送路径 |

## 成功流程摘要

```bash
export PATH="$HOME/.hermes/pan-cli/bin:$PATH"
rm -f ~/.hermes/pan-cli/quark-config/qrcode.png

PAN_CLI_HOME=~/.hermes/pan-cli \
PAN_MANAGER_SCRIPT_DIR=~/.hermes/skills/pan-manager/scripts \
PLAYWRIGHT_BROWSERS_PATH=~/.hermes/pan-cli/playwright-browsers \
~/.hermes/pan-cli/bin/quark-login &

while [ ! -s ~/.hermes/pan-cli/quark-config/qrcode.png ]; do sleep 0.5; done
```

二维码出现后立即发送；登录完成后执行：

```bash
kuake user
```

## 已验证账号

| 网盘 | 验证命令 |
|------|----------|
| 夸克 | `kuake user` |
| 百度 | `BaiduPCS-Go who` |
| PikPak | `ppcli account info -F json` |
