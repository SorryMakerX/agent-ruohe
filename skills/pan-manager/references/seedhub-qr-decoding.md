# SeedHub 二维码提取与解码

## 问题背景

SeedHub 部分夸克资源跳转到扫码转存页，页面不暴露文字链接，只提供 `#qrcode img[src^="data:image"]` 的 base64 编码二维码。

## 2026-05-20 事件：损坏的二维码

**现象**：从 SeedHub 提取 base64 后直接用 `write_file` 保存为 `.png`，文件仅 5046 字节。用户收到后反馈「这是啥玩意」，二维码无法识别。

**根因**：`write_file` 工具写入的是 base64 **文本字符串**，未做 base64 解码。5046 字节是文本长度，不是解码后的 PNG 二进制数据。

**正常二维码大小**：解码后的 PNG 应为 **15-25KB**（200×200 像素）。

## 正确提取链路

### 步骤 1：提取 data URI

```javascript
// browser_console
const src = document.querySelector('#qrcode img').getAttribute('src');
// 返回: "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA..."
```

### 步骤 2：分离并解码 base64

**方式 A：纯 bash（推荐）**
```bash
# 假设 browser_console 返回的 src 已保存到变量
DATA_URI="data:image/png;base64,iVBORw0KGgo..."
# 去掉前缀，解码
echo "$DATA_URI" | sed 's|data:image/png;base64,||' | base64 -d > /tmp/qr.png
# 验证
file /tmp/qr.png  # 应显示: PNG image data, 200 x 200, 8-bit/color RGBA
ls -la /tmp/qr.png  # 应约 15-25KB
```

**方式 B：Python**
```bash
python3 -c "
import base64, re
data_uri = 'data:image/png;base64,iVBORw0KGgo...'
b64 = data_uri.split(',')[1]
open('/tmp/qr.png','wb').write(base64.b64decode(b64))
"
```

**方式 C：Node.js**
```bash
node -e "
const fs = require('fs');
const dataUri = 'data:image/png;base64,iVBORw0KGgo...';
const b64 = dataUri.split(',')[1];
fs.writeFileSync('/tmp/qr.png', Buffer.from(b64, 'base64'));
"
```

### 步骤 3：发送（Telegram 会话）

```
MEDIA:/tmp/qr.png
```

或在回复中嵌入 `MEDIA:/tmp/qr.png`。

### 步骤 4：清理

```bash
rm /tmp/qr.png
```

## 错误做法（不要这样做）

```
# ❌ 直接把 data URI 文本写入文件
write_file content="data:image/png;base64,iVBORw0..." path="/tmp/qr.png"
# 结果：5KB 文本文件，不是 PNG，无法识别
```

## 快速验证脚本

```bash
#!/bin/bash
# verify_qr.sh - 验证二维码文件是否有效
FILE="$1"
if [ ! -f "$FILE" ]; then echo "文件不存在"; exit 1; fi
SIZE=$(stat -c%s "$FILE")
if [ "$SIZE" -lt 10000 ]; then
  echo "⚠️ 文件仅 ${SIZE}B，可能未正确解码 base64"
  file "$FILE"
  exit 1
fi
echo "✅ 文件大小正常: ${SIZE}B"
file "$FILE"
```

## 关联文档

- `references/seedhub-qr-extraction.md` — 禁止验证死循环的约束
- `references/telegram-media-timeout.md` — Telegram 发图路径选择
