# Telegram 二维码发送策略

## 结论

二维码文件能生成，但不同发送路径稳定性不同。不要把 `send_message_tool` 当作 Telegram 图片发送主路径。

## 路径对照

| 路径 | 是否推荐 | 原因 |
|------|----------|------|
| Telegram gateway 最终回复 `MEDIA:/path.png` | 可用 | 只在 Telegram 对话最终回复中生效，走 live adapter |
| 直接 Bot API `sendDocument` | 推荐用于 CLI/API/跨会话主动推送 | 可显式配置代理和 timeout |
| `send_message_tool` + `MEDIA:` | 禁止作为主路径 | 临时新建 Bot，容易绕过 gateway 代理/timeout，出现 5 秒超时 |
| ClawChat upload | 可作为 ClawChat fallback | 上传后返回 URL，不依赖 Telegram Bot API |
| 直接告诉用户本地路径 | 最后保底 | 二维码 TTL 短，失败后不要反复重试 |

## 为什么 `send_message_tool` 会超时

`send_message_tool` 的 Telegram 路径会临时创建 `Bot(token=token)` 再 `send_photo`。它不是 gateway 已连接的 live Telegram adapter，因此可能没有继承 `http://127.0.0.1:7890` 代理和长 timeout。日志表现通常是：

```text
tools.send_message_tool: Failed to send media ... qrcode.png: Timed out
Tool send_message returned error (5.03s)
```

这不是二维码生成失败。先确认文件：

```bash
ls -l ~/.hermes/pan-cli/quark-config/qrcode.png
file ~/.hermes/pan-cli/quark-config/qrcode.png
```

## Telegram 对话内：最终回复 MEDIA

如果当前会话本身来自 Telegram，最终回复可以直接包含：

```text
MEDIA:${HERMES_HOME:-$HOME/.hermes}/pan-cli/quark-config/qrcode.png
```

前提：这必须是 gateway 准备发回 Telegram 的最终回复。CLI/API/OpenCode 会话里输出 `MEDIA:` 只会显示成普通文本。

## CLI/API/跨会话：Bot API 直发

```bash
set -a
. ~/.hermes/.env
set +a

curl -sS --proxy http://127.0.0.1:7890 \
  --connect-timeout 10 --max-time 60 \
  -X POST "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/sendDocument" \
  -F "chat_id=${TELEGRAM_HOME_CHANNEL}" \
  -F "document=@${HERMES_HOME:-$HOME/.hermes}/pan-cli/quark-config/qrcode.png"
```

响应包含 `"ok":true` 即成功。

## 失败处理

1. 不要循环重试 Telegram 图片上传。
2. 立即给用户绝对路径：`${HERMES_HOME:-$HOME/.hermes}/pan-cli/quark-config/qrcode.png`。
3. 提醒二维码有效期很短，让用户马上打开扫码。
4. Telegram 连接问题另行排查，不阻塞登录流程。
