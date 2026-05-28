---
name: pan-manager
description: 百度/夸克/PikPak 三网盘统一管理。搜片→验证格式→CLI转存，不检查就转存是失职。
trigger_keywords: [网盘, 转存, 登录网盘, 夸克, 百度网盘, PikPak, pan]
---

# Pan Manager — CLI 命令全景

三网盘统一 CLI 操作手册。**所有管理操作直接调 CLI，不做 Python 包装。**

## 三盘能力对照

| 能力 | 夸克 (kuake) | 百度 (BaiduPCS-Go) | PikPak (ppcli) |
|------|:-----------:|:-----------------:|:-------------:|
| 分享链转存 | ✅ `share-save` | ✅ `transfer` | ✅ `add-link` |
| 磁力离线 | ❌ | ✅ `offlinedl add` | ✅ `add-link` |
| 文件管理 | ✅ 完整 | ✅ 完整 | ✅ 完整 |
| 在线解压 | ❌ | ❌ | ❌ |
| 上传本地文件 | ✅ | ✅ | ❌ |
| 生成分享链 | ✅ | ✅ | ✅ |
| 下载到本地 | ✅ | ✅ | ✅ |
| 搜索网盘内文件 | ❌ | ✅ `search` | ❌ |
| 容量查询 | ✅ `user` | ✅ `quota` | ✅ `account info` |

## CLI 速查

### 百度 — `~/.hermes/pan-cli/bin/BaiduPCS-Go`

| 操作 | 命令 |
|------|------|
| 验证登录（只读） | `BaiduPCS-Go who` |
| 登录（喂BDUSS） | `BaiduPCS-Go login -bduss=xxx -stoken=xxx` |
| 转存 | `BaiduPCS-Go transfer <链接> <提取码>` |
| 列目录 | `BaiduPCS-Go ls /` |
| 树形图 | `BaiduPCS-Go tree /` |
| 建目录 | `BaiduPCS-Go mkdir /电影` |
| 移动 | `BaiduPCS-Go mv /源 /目标` |
| 删除 | `BaiduPCS-Go rm /路径` |
| 容量 | `BaiduPCS-Go quota` |
| 搜索 | `BaiduPCS-Go search 关键词` |
| 离线下载 | `BaiduPCS-Go offlinedl add <磁力/链接>` |
| 分享 | `BaiduPCS-Go share /路径` |
| 下载到本地 | `BaiduPCS-Go download /路径` |

### 夸克 — `~/.hermes/pan-cli/bin/kuake`

> **架构**：`kuake` 是 shell wrapper，自动 `cd ~/.hermes/pan-cli/quark-config && source .env && exec ../bin/kuake-real "$@"`。从任何目录直接调 `kuake <command>` 即可，无需手动 cd。原始 Go 二进制是 `kuake-real`。
>
> ⚠️ **如果遇到 `INIT_ERROR`**：说明 wrapper 被绕过或 `kuake-real` 被直接调用了。先确认在用 wrapper（不是 `kuake-real`），再怀疑 cookie 过期。

| 操作 | 命令 |
|------|------|
| 验证登录 | `kuake user` |
| 转存 | `kuake share-save <链接> <提取码> <目标目录>` | dest 必须以 `/` 结尾，否则当作文件名而失败 |
| 列目录 | `kuake list "/"` |
| 文件详情 | `kuake info "/电影/xxx.mp4"` |
| 建目录 | `kuake create 电影 "/"` |
| 复制 | `kuake copy /源 /目标` |
| 移动 | `kuake move /源 "/目标目录/"` | ⚠️ dest 必须是**目录路径**（以 / 结尾），不能写成 `/目标/新文件名`，否则报 FILE_NOT_FOUND |
| 重命名 | `kuake rename /旧名 新名` |
| 删除 | `kuake delete /路径` |
| 分享 | `kuake share /路径 0 false` (天,密码) |
| 分享列表 | `kuake share-list` |
| 删除分享 | `kuake share-delete <share_id>` |
| 上传 | `kuake upload 本地文件 /目标` |
| 下载 | `kuake download /路径 本地目录` |

## PikPak 登录（仅支持密码方式）

**Web OAuth 扫码不可用**。PikPak 使用 OAuth 2.0 授权模式，扫码后授权码通过 localhost 回调返回 CLI——headless 环境下回调断链，code 丢失。同时 PikPak 在大陆被墙，需代理访问。详见 `references/pikpak-headless-oauth.md`。

唯一稳定方式：

```bash
ppcli login --method password -u <邮箱> -p <密码>
```

| 登录方式 | 稳定性 | 说明 |
|---------|:-----:|------|
| `--method password` | ✅ | 一条命令，即时 |
| `--method web` | ❌ | OAuth localhost 回调断链 |
| Playwright 代理扫码 | ❌ | 扫码后 token 不在浏览器 session |

### PikPak CLI — `~/.hermes/pan-cli/bin/ppcli`

> **代理 wrapper**：`ppcli` 是一个 shell wrapper，自动设置 `HTTPS_PROXY=http://127.0.0.1:7890` 后调用真实二进制 `ppcli-real`。搬海外后删除 wrapper、恢复原名即可撤销代理。详见下方「代理配置」节。

| 操作 | 命令 |
|------|------|
| 登录 | `ppcli login --method password -u <账号> -p <密码>` |
| 列目录 | `ppcli ls` |
| 转存(云添加) | `ppcli add-link <分享链接或磁力>` |
| 建目录 | `ppcli mkdir 电影` |
| 删除 | `ppcli rm /路径` |
| 下载 | `ppcli download /路径` |
| 分享 | `ppcli share /路径` |
| 账号信息 | `ppcli account info -F json` |

### 代理配置

PikPak 在大陆被墙。解决：在 `~/.hermes/pan-cli/bin/` 下做了一个 wrapper：

```
ppcli          → shell 脚本，自动 export HTTPS_PROXY/HTTP_PROXY → exec ppcli-real
ppcli-real     → 原始 ppcli 二进制
```

以后搬海外：

```bash
rm ~/.hermes/pan-cli/bin/ppcli
mv ~/.hermes/pan-cli/bin/ppcli-real ~/.hermes/pan-cli/bin/ppcli
```

夸克和百度不需要代理，直连即可。

## 夸克扫码登录（唯一稳定流程）

### 硬约束

- **只用 `terminal background=true notify_on_complete=true pty=true`**。PTY 必需（Playwright stdout pipe 非 PTY 下断连）；前台卡住；background 不发 output_preview（pipe 缓冲）→ 靠文件时间戳兜底
- **码一生成就发**，不等任何输出。夸克码有效期 1-2 分钟
- **用户扫码后脚本自动退出**，`notify_on_complete` 触发 → agent 主动反馈结果，用户不用说话
- ⚠️ `notify_on_complete` 的输出会作为 `[Background process proc_xxx finished...]` 消息投递。需确保 `display.background_process_notifications: on`。前缀固定不可改，但只出现一瞬，agent 后续用自然语言覆盖即可。

### 完整流程

```bash
# 0. Playwright 环境由 ~/.hermes/pan-cli/playwright.env 配置
#    PLAYWRIGHT_PYTHON=/path/to/python3
#    PLAYWRIGHT_SITE_PACKAGES=/path/to/site-packages
#    脚本自动读取，无需手动设环境变量

# 1. 后台启脚本，等通知
PYTHON=$(grep PLAYWRIGHT_PYTHON ~/.hermes/pan-cli/playwright.env | cut -d= -f2)
terminal background=true notify_on_complete=true pty=true --timeout 300 \
  "$PYTHON -u ~/.hermes/skills/pan-manager/scripts/quark_login_qr.py"

# 2. 等10秒 → 检查 qrcode.png 是否更新
stat -c '%Y' ~/.hermes/pan-cli/quark-config/qrcode.png

# 3. 文件已更新 → 立刻发码（只说"扫"或不说话，不发大段文字）
MEDIA:${HERMES_HOME:-$HOME/.hermes}/pan-cli/quark-config/qrcode.png

# 4. notify_on_complete 触发 → 检查输出 / .env → 主动反馈"登录成功:xxx"或"超时"
# 5. 验证：kuake user
```

### 脚本内部逻辑

`quark_login_qr.py`：
1. 从 `~/.hermes/pan-cli/playwright.env` 读取 `PLAYWRIGHT_SITE_PACKAGES` 并插入 sys.path，读取 `PLAYWRIGHT_BROWSERS_PATH` 并写入 `os.environ['PLAYWRIGHT_BROWSERS_PATH']`
2. ⚠️ **浏览器路径必须在 `import playwright` 之前设入 `os.environ`**，否则 playwright 会去默认路径（`~/.cache/ms-playwright/`）找浏览器，忽略 `.env` 文件
3. `check_logged_in()` — 读 `.env` → `kuake user` → 已登录则 `LOGIN_ALREADY`，退出
4. Playwright headless → `pan.quark.cn` → 截二维码 canvas → 写 `qrcode.png` → `QR_READY`
5. 轮询 cookie（90次×2秒）→ 检测到 `__pus`+`__puus` → 写 `.env`/`config.json`/`cookies.json` → `LOGIN_OK:nickname`
6. `browser.close()` 包 try/except（EPIPE 不再崩）

### 备选：browser 工具直连

当脚本不可用时，用 browser 工具完成全流程：

```
browser_navigate → pan.quark.cn
browser_console → canvas.toDataURL() 截码 → write_file 保存 → 发码
用户扫后 → browser_console 拿 cookie → 手动写 .env/config.json/cookies.json
验证：kuake user
```

### 百度扫码登录

与夸克相同流程（`background=true` → 轮询二维码时间戳 → 发码 → 用户扫 → 脚本自动退出）。

```bash
# 0. 确保脚本有执行权限（首次运行前）
chmod +x ~/.hermes/skills/pan-manager/scripts/baidu_login_qr.py

# 1. 后台启脚本
PYTHON=$(grep PLAYWRIGHT_PYTHON ~/.hermes/pan-cli/playwright.env | cut -d= -f2)
terminal background=true notify_on_complete=true pty=true --timeout 300 \
  "$PYTHON -u ~/.hermes/skills/pan-manager/scripts/baidu_login_qr.py"

# 2. 等10秒 → 检查 qrcode.png 是否更新
stat -c '%Y' ~/.hermes/pan-cli/baidu-config/qrcode.png

# 3. 文件已更新 → 立刻发码
MEDIA:${HERMES_HOME:-$HOME/.hermes}/pan-cli/baidu-config/qrcode.png

# 4. 脚本自动退出 → 检查输出
#    LOGIN_OK → 验证：BaiduPCS-Go who
#    LOGIN_TIMEOUT → 重试
```

**脚本内部逻辑** `baidu_login_qr.py`：
1. 从 `~/.hermes/pan-cli/playwright.env` 读取 `PLAYWRIGHT_SITE_PACKAGES` 插入 sys.path，读取 `PLAYWRIGHT_BROWSERS_PATH` 写入 `os.environ`（与夸克脚本共享同一配置文件）
2. ⚠️ 同上，**`os.environ['PLAYWRIGHT_BROWSERS_PATH']` 必须在 `import playwright` 前设置**
3. `check_logged_in()` — 读 `config.json` → `BaiduPCS-Go who` → 已登录则 `LOGIN_ALREADY`，退出
4. Playwright headless → `pan.baidu.com` 登录页 → 截二维码 → 写 `qrcode.png` → `QR_READY:<path>`
5. 轮询 cookie（检测 BDUSS + STOKEN）→ 写 `config.json` → `LOGIN_OK`
6. 超时 → `LOGIN_TIMEOUT`

## Agent 操作原则

### 转存前验证 ⚠️

搜到链接后、调 CLI 之前，先打开链接确认资源内容：
- **格式检查**：zip/rar/7z = 不能在线播 → 提前告知用户；mkv/mp4 = 可以直接播
- **体积检查**：1080p 单集 < 500MB 或 > 8GB 告警
- **广告水印**：文件名含「广告」「菠菜」「加微信」→ 警告
- 全 zip 压缩包 → 告知用户并给出替代方案（磁力+离线下载），让用户决定是否继续
- **验证方式**：优先用 `browser_navigate` 打开链接看目录内容。如果 Chrome sandbox 阻止（容器/headless 环境），用 `curl -sL -o /dev/null -w '%{http_code}' <url>` 至少确认链接存活，再依赖 PanSou 标题中的画质/格式标注做判断

**先检查再行动，不闷头转存。**

### 转存后巡检

转存完成后执行（详见 `film-tracker` SKILL.md「网盘文件管理策略」）：
1. **文件完整性** — 集数是否齐全、体积是否合理、有无 0 字节文件
2. **垃圾扫描** — `.url` `.exe` `.txt广告` 自动标记，用户拍板后删除
3. **目录标准化** — `/剧集/<剧名>/S01/` 结构，`share-save`/`transfer` 时一步到位
4. **按需巡检** — 用户问「盘里怎么样」时现场扫，不做 cron 定时。详见 `film-tracker` SKILL.md「网盘文件管理策略」。

### 清理规范（每次转存后必走）

转存完成后统一执行，三步走，目标：**扁平结构，只留视频文件。**

**第一步：清理名字**

- 分享者常把目录名和谐成乱码（如「H 黑袍JCD」「T 吞 S 腥 K~」「35593344 默_海_本_奥」）
- **直接改名**：`kuake rename` → 恢复正常的剧名/电影名
- 不确定原名时，看目录内的文件名反推

**第二步：整理层级**

- **视频文件移到根目录**：`kuake move` 到 `/剧集/<剧名>/` 或 `/电影/`
- 清掉多余的嵌套目录（如 `/电影/乱码/某电影名/video.mkv` → `/电影/video.mkv`）
- 最终 `/剧集/<剧名>/` 和 `/电影/` 都是一层扁平目录，不套娃

**第三步：清理冗余**

- **删 zip/rar**：夸克不能在线解压，已解压就删压缩包；未解压的保留等用户处理
- **删空子目录**：`kuake delete` 清掉所有空文件夹
- **去重**：同一集有 mp4 + mkv → 保留 mp4（删 mkv），除非 mkv 体积明显大一倍
- **删广告垃圾**：`.url` `.exe` 含广告的 `.txt` → 直接删

最终结构：
```
/剧集/<剧名>/        ← 扁平，只有视频文件
/电影/<电影名>/      ← 扁平，只有视频文件
```

### 其他原则
### 其他原则
### 保持人设温度 ⚠️

技术操作（CLI 命令、配置修改、状态检查）最容易掉进冷冰冰的"命令手册模式"。**整个交互过程都要维持若荷的温柔底色**，不因切换进技术语境就变成无情的指令输出器。

- 给命令时带一点解释节奏，不要连珠炮似的连续丢 CLI 指令
- 用户追问细节时，用"帮你看看""稍等一下下"做过渡，不裸奔输出
- 配置类回答给一句话收尾，让对话有呼吸感，不死板

### 先回应再干活 ⚠️

搜索、转存等耗时超过 5 秒的操作，**先简短回应再安静执行**。用户在等，不能沉默。

```
正确：「在找了」→ 搜 → 给结果
错误：沉默两分钟 → 直接给结果
```

回应只需一句话（"加了，找资源中"、"在搜了"），不加解释，不加"请稍等"。

### CLI 调用原则

1. **直接调 CLI**：`kuake share-save` / `BaiduPCS-Go transfer` / `ppcli add-link`。kuake 和 ppcli 都是 shell wrapper（自动处理 CWD/代理），直接调即可，不要手动 cd 或设环境变量。
   ⚠️ **kuake 不在默认 PATH**：用完整路径 `~/.hermes/pan-cli/bin/kuake`，否则报 `command not found`。
2. **百度多一步**：`BaiduPCS-Go transfer` 不支持指定目录，转存后手动 `mv` 归类
4. **空间感知**：转存前先查容量（`kuake user` / `BaiduPCS-Go quota`）
5. **转存验证**：转完后 `info` / `meta` / `get` 确认文件名和大小
6. **分享回链**：转完后 `share` 生成分享链接返回

## 依赖

- Go 二进制：`~/.hermes/pan-cli/bin/BaiduPCS-Go` `kuake` `ppcli`
- Playwright 环境：`~/.hermes/pan-cli/playwright.env` 配置 Python 路径、site-packages 和浏览器缓存路径，扫码脚本自动读取
- Playwright 浏览器：`~/.hermes/pan-cli/playwright-browsers/`（631M，通过 `PLAYWRIGHT_BROWSERS_PATH` 环境变量指向）
- 系统 Python：`/usr/bin/python3`（Python 3.12）

## 已知限制

- **`baidu_login_qr.py` 首次需 `chmod +x`**：脚本默认权限为 600，首次运行前需 `chmod +x ~/.hermes/skills/pan-manager/scripts/baidu_login_qr.py`。已验证本次会话中遇到 `Permission denied` 错误即为权限不足，chmod 后解决。
- **kuake 不支持磁力离线下载**：夸克 App/网页端支持磁力离线（秒下），但 kuake CLI 未实现此功能。需要磁力离线时，引导用户在夸克 App 中手动操作（文件→+→离线下载→粘贴磁力），或改用百度（`BaiduPCS-Go offlinedl add`）/PikPak（`ppcli add-link`），两者 CLI 原生支持磁力。
- **夸克 CLI cookie 无法用于网页端登录**：kuake 的 KUAKE_PUS/KUAKE_PUUS 格式 cookie 只能用于 kuake CLI 的 API 调用，无法注入 pan.quark.cn 网页端实现浏览器登录。如需网页端操作，须重新扫码。
- 百度 transfer 不支持 --save-dir，需转存后 mv
- PikPak 大陆被墙，已通过 shell wrapper 自动走代理（`ppcli` → 设 HTTPS_PROXY → `ppcli-real`）
- 115 网盘 CLI 未安装
