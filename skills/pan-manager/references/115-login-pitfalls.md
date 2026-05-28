# 115 登录踩坑记录

## 登录方式

115 只支持 cookie 登录，CLI 入口 `115cli login -cookies "UID=xxx;CID=xxx;SEID=xxx;KID=xxx"`。

cookie 获取方式：
1. **扫码**（推荐）：`python3 ~/.hermes/skills/pan-manager/scripts/login_115_qr.py login`
2. **手动复制**：用户按 F12 → Application → Cookies，复制四个值

## 脚本 login_115_qr.py

### 两种模式

| 模式 | 命令 | 用途 |
|------|------|------|
| `login` | `...login_115_qr.py login` | 生成二维码 → 输出 `HERMES_MEDIA` 标记 → 等待扫码 → 抓 cookie → 登录 |
| `login-nowait` | `...login_115_qr.py login-nowait` | 只生成二维码，不等待 |

### 当前脚本保证的事情

- ✅ 生成二维码文件
- ✅ 输出 `HERMES_MEDIA:/absolute/path`
- ✅ 扫码成功后直接读当前浏览器 cookie，不关闭浏览器

**脚本本身不承诺自动发图。** 发图由外层运行环境决定。

## 致命坑

### 1. 二维码 TTL 60 秒

115 的二维码有效期约 **60 秒**，生成后必须立刻扫码。超时后旧码作废。

**后果**：用户扫了旧码，脚本在等新码，永远对不上。

**解决**：
- 告诉用户"快扫，60秒过期"
- 如果超时，重新跑 `login` 模式，同时盯着输出

### 2. 每次运行生成新码

`login` 模式每次运行都会重新开浏览器、生成新二维码。用户扫的是**上一张**码，新脚本在等**新码**。

**后果**：用户说"扫了"但脚本检测不到登录。

**解决**：
- 用户准备好后再跑脚本
- 或者改用手动给 cookie 的方式

### 3. 登录检测元素多变

115 的登录标志元素不固定，早期用 `#js-ch-member-face_par`，实际扫码后页面会跳转到 `https://115.com/storage/allfiles?cid=0&mode=wangpan`。

**解决**：脚本现在多维度检测：
- 多个 CSS 选择器轮询
- 页面关键词（"退出"、"个人中心"等）
- URL 是否从 `https://115.com/` 跳转走

### 4. greenlet C 扩展编译问题

系统 Python 的 greenlet 可能编译损坏，导致 playwright 跑不起来。

**症状**：`ModuleNotFoundError: No module named 'greenlet._greenlet'`

**解决**：用 `pip install greenlet --break-system-packages` 重装，或直接用脚本（脚本用系统 Python + 用户 site-packages）。

### 5. 不要中断脚本

脚本运行时不要按 Ctrl+C 中断。轮询机制是每 2 秒检查一次，中断后 cookie 没抓到。

**正确做法**：让脚本完整跑完 60 秒，或等检测到登录成功后自动退出。

### 6. 脚本不读 playwright.env — 需手动设浏览器路径

`login_115_qr.py` 不会像 `quark_login_qr.py` / `baidu_login_qr.py` 那样自动从 `~/.hermes/pan-cli/playwright.env` 读取 `PLAYWRIGHT_BROWSERS_PATH`。直接运行时 playwright 会去默认路径 `~/.cache/ms-playwright/` 找浏览器，因文件不存在而崩溃。

**症状**：
```
BrowserType.launch: Executable doesn't exist at ${HOME}/.cache/ms-playwright/chromium_headless_shell-1217/...
```

**解决**：运行脚本前手动 export 环境变量：
```bash
PLAYWRIGHT_BROWSERS_PATH=${HERMES_HOME:-$HOME/.hermes}/pan-cli/playwright-browsers \
  /usr/bin/python3 ~/.hermes/skills/pan-manager/scripts/login_115_qr.py login
```

### 7. 二维码输出位置与格式

`login_115_qr.py` 将二维码保存为 **GIF** 格式，路径在 `~/.hermes/pan-cli/115-config/outbound/qrcode_<timestamp>.gif`（不是 png，也不是 config 根目录）。发码时需用 `ls` 找到最新文件名再发。

```bash
# 1. 验证是否已登录
~/.hermes/pan-cli/bin/115cli userinfo

# 2. 未登录则跑扫码脚本（用户准备好手机）
/usr/bin/python3 ~/.hermes/skills/pan-manager/scripts/login_115_qr.py login

# 3. 脚本会输出二维码文件和 `HERMES_MEDIA` 标记，用户扫码后脚本自动抓 cookie 登录

# 4. 验证
~/.hermes/pan-cli/bin/115cli userinfo
```

## 手动 cookie 登录（fallback）

如果扫码一直超时，让用户：
1. 打开 115.com，扫码登录网页版
2. F12 → Application → Cookies
3. 复制 `UID`、`CID`、`SEID`、`KID`
4. Agent 执行：
   ```bash
   ~/.hermes/pan-cli/bin/115cli login -cookies "UID=xxx;CID=xxx;SEID=xxx;KID=xxx"
   ~/.hermes/pan-cli/bin/115cli userinfo
   ```
