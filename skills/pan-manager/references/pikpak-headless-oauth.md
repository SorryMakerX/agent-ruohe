# PikPak Headless OAuth 绕过方案

## 背景

`ppcli login --method web` 走 PikPak OAuth 2.0 授权流程：
1. ppcli 启动本地 HTTP 服务器监听 `http://localhost:PORT`
2. ppcli 打开浏览器 → PikPak 授权页
3. 用户扫码确认
4. PikPak 服务器 HTTP 重定向到 `http://localhost:PORT/callback?code=xxx`
5. ppcli 接收 code，完成登录

在 headless 环境下，步骤 2 的浏览器打不开，步骤 4 的 localhost 回调也无法触发。

## 与夸克/百度扫码的本质区别

| 维度 | 夸克/百度 | PikPak |
|------|---------|--------|
| 登录方式 | 网页内登录 | OAuth 2.0 第三方授权 |
| Cookie 流转 | 浏览器 session 内 | 不写浏览器 Cookie |
| 授权码 | Cookie 直接写入浏览器 | code 通过 HTTP 重定向回 localhost |
| headless 兼容 | ✅ Playwright 直接接管 | ❌ localhost 回调断链 |

夸克/百度是"登录网页版"——码扫完，Cookie 直接落在浏览器 session 里，Playwright 全程盯着同一个 session 就能拿到。PikPak 是"授权第三方应用"——中间多了 localhost 回调环节。

## `--no-launch-browser` manual 模式

`ppcli login --method web --no-launch-browser --verbose` 走 manual 授权：
- 输出授权 URL → 用户手动打开浏览器
- 授权完成后页面应显示 authorization code
- 用户输入 code 给 ppcli

但实测 PikPak 的 `display=manual` 页面扫码后直接跳回登录页（`/drive/login`），不显示 code。

## Playwright 绕过尝试（未完全走通）

```python
# 1. 获取授权 URL
# ppcli login --method web --no-launch-browser --verbose
# → https://mypikpak.com/drive/auth-center?client_id=...&display=manual&response_type=code&scope=

# 2. Playwright 走代理打开（PikPak 大陆被墙）
browser = await p.chromium.launch(
    headless=True,
    proxy={'server': 'http://127.0.0.1:7890'}
)
page = await ctx.new_page()
await page.goto(auth_url, wait_until='domcontentloaded')

# 3. 点二维码图标
await page.click('[class*=qr]')

# 4. 截图发给用户扫码
await page.screenshot(path='/tmp/pikpak_qr.png')

# 5. 监控 URL 变化等 code=
while True:
    u = page.url
    if 'code=' in u:
        code = re.search(r'code=([^&\s]+)', u).group(1)
        break
    await asyncio.sleep(2)
```

**失败点**：授权完成后页面重定向到 `/drive/login` 而非带 code 的 URL。Playwright 加 console 监控发现页面在持续探测 localhost 桌面客户端端口（19999-20005），但 OAuth code 始终未出现在 URL 或页面中。扫码后 PikPak App 显示「登录成功」，但网页端仅跳转回登录页，code 丢失。

## 结论

推荐直接用 `ppcli login --method password`。headless OAuth 绕过目前无稳定方案，暂作参考记录。
