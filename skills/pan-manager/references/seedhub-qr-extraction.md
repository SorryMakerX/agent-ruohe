# SeedHub 二维码提取 — 致命约束案例

## 背景

SeedHub 的网盘资源页（`/link_start/?redirect_to=pan_id_xxx`）使用隐藏二维码：

```html
<div id="qrcode" title="网盘转存">
  <canvas width="200" height="200" style="display: none;"></canvas>
  <img src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAMg...">
</div>
```

`img` 标签的 `src` 就是完整 base64 编码的二维码 PNG。不需要点击、不需要等渲染、不需要截图确认。

## 错误示范（2026-05-20  session）

拿到 base64 后做了：
1. `browser_vision` 截图看页面有没有码 — 多余，base64 已在手
2. 换 pan_id 重试 — 多余，所有链接都是同一种扫码页
3. 再次 `browser_vision` — 多余
4. 查 DOM 事件监听器 — 多余

结果：5 次无效验证 + 2 次换链接 = 十几分钟空转，二维码 TTL 耗尽，用户空等。

## 正确路径

```
browser_console 提取 base64
    │
    ▼
write_file /tmp/seedhub_qr.png (base64 decode)
    │
    ▼
curl -F document=@/tmp/seedhub_qr.png \
  "https://api.telegram.org/bot<TOKEN>/sendDocument?chat_id=<CHAT_ID>"
    │
    ▼
rm /tmp/seedhub_qr.png
```

全程 3 步，30 秒内完成。

## 铁律

- **browser_console 返回数据 = 已拿到目标数据**
- **下一步必须是 write_file / curl / 清理，禁止任何验证**
- **多一步验证 = 浪费 15-30 秒，5 步就是 10+ 分钟**

这条约束已硬化进 pan-manager SKILL.md 的"致命约束"章节。
