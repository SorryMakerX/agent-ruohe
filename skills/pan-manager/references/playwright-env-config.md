# Playwright 环境配置说明

两套扫码登录脚本（`quark_login_qr.py` / `baidu_login_qr.py`）共享同一配置文件：

**路径**：`~/.hermes/pan-cli/playwright.env`

**格式**：
```
PLAYWRIGHT_PYTHON=/usr/bin/python3
PLAYWRIGHT_SITE_PACKAGES=${HOME}/.local/lib/python3.12/site-packages
PLAYWRIGHT_BROWSERS_PATH=${HERMES_HOME:-$HOME/.hermes}/pan-cli/playwright-browsers
```

**各变量含义**：
| 变量 | 用途 | 谁读取 |
|------|------|--------|
| `PLAYWRIGHT_PYTHON` | Python 解释器路径 | agent 构造 terminal 命令时提取 |
| `PLAYWRIGHT_SITE_PACKAGES` | playwright Python 包所在目录 | 脚本插入 `sys.path` |
| `PLAYWRIGHT_BROWSERS_PATH` | Chromium 浏览器缓存目录 | 脚本设入 `os.environ`，playwright 启动浏览器前读取 |

**关键约束**：
- `PLAYWRIGHT_SITE_PACKAGES` 插入 `sys.path` 和 `PLAYWRIGHT_BROWSERS_PATH` 设入 `os.environ` **都必须在 `from playwright.async_api import async_playwright` 之前完成**，否则 playwright 会去默认路径（`~/.cache/ms-playwright`）找浏览器而失败
- 不要重复安装 playwright 或浏览器。`.local` 已有 Python 包，`pan-cli/playwright-browsers` 已有 Chromium（~631MB）
- 两个脚本代码中各自独立读取此文件，结构相同
