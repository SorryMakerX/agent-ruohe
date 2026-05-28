# 网盘登录 Runbook

## 总原则

先验证现有凭证，只有无效时才登录。不要因为用户说“登录”就直接清 cookie 或扫码。

```bash
export PATH="$HOME/.hermes/pan-cli/bin:$PATH"
kuake user
BaiduPCS-Go who
ppcli account info -F json
115cli userinfo
```

## 夸克登录

### 1. 检查现有登录

```bash
kuake user
ls ~/.hermes/pan-cli/quark-config/cookies.json
```

如果 `kuake user` 返回账号信息，直接结束。

### 2. 清理旧码和过期凭证

仅当确认未登录或用户明确要求重置时执行：

```bash
rm -f ~/.hermes/pan-cli/quark-config/.env \
      ~/.hermes/pan-cli/quark-config/config.json \
      ~/.hermes/pan-cli/quark-config/cookies.json \
      ~/.hermes/pan-cli/quark-config/qrcode.png
```

### 3. 后台启动扫码脚本

禁止 `pty=true`。PTY 超时或 Ctrl+C 会向子进程传信号，导致浏览器关闭，二维码服务端会话失效。

```bash
PAN_CLI_HOME=~/.hermes/pan-cli \
PAN_MANAGER_SCRIPT_DIR=~/.hermes/skills/pan-manager/scripts \
PLAYWRIGHT_BROWSERS_PATH=~/.hermes/pan-cli/playwright-browsers \
~/.hermes/pan-cli/bin/quark-login &
```

### 4. 轮询二维码

```bash
while [ ! -s ~/.hermes/pan-cli/quark-config/qrcode.png ]; do sleep 0.5; done
```

出码后立即按 `telegram-media-timeout.md` 发送。不要等待长输出。

**⚠️ 发送后立即自动轮询登录结果，不要等用户说"好了"！**

用户扫码需要时间，但你没资格停下来等。发完二维码后立刻开始循环验证 CLI 登录状态：

```bash
# 夸克
for i in $(seq 1 30); do
  result=$(kuake user 2>&1)
  if echo "$result" | grep -q '"success": true'; then
    echo "LOGIN_OK: $(echo "$result" | python3 -c 'import json,sys;print(json.load(sys.stdin)["data"]["nickname"])')"
    break
  fi
  sleep 2
done
```

```bash
# 百度（注意：baidu-login 脚本只写 config.json，不写 BaiduPCS-Go 配置）
for i in $(seq 1 30); do
  if [ -s ~/.hermes/pan-cli/baidu-config/config.json ]; then
    BDUSS=$(python3 -c "import json;print(json.load(open('$HOME/.hermes/pan-cli/baidu-config/config.json'))['bduss'])")
    STOKEN=$(python3 -c "import json;print(json.load(open('$HOME/.hermes/pan-cli/baidu-config/config.json'))['stoken'])")
    BaiduPCS-Go login -bduss="$BDUSS" -stoken="$STOKEN" 2>&1
    break
  fi
  sleep 2
done
# 喂完凭证后再验证
BaiduPCS-Go who
```

轮询间隔 2 秒，最多 60 秒。超时未登录则告知用户扫码可能过期。

### 5. 验证结果

```bash
kuake user
rm -f ~/.hermes/pan-cli/quark-config/qrcode.png
```

## 百度登录

### 1. 检查现有登录

```bash
BaiduPCS-Go who
```

百度配置文件实际在 `~/.config/BaiduPCS-Go/pcs_config.json`。

### 2. 启动扫码

```bash
rm -f ~/.hermes/pan-cli/baidu-config/qrcode.png
PAN_CLI_HOME=~/.hermes/pan-cli \
PLAYWRIGHT_BROWSERS_PATH=~/.hermes/pan-cli/playwright-browsers \
~/.hermes/pan-cli/bin/baidu-login &
```

```bash
while [ ! -s ~/.hermes/pan-cli/baidu-config/qrcode.png ]; do sleep 0.5; done
```

出码后立即发送。发送后不要等用户说"好了"，立刻轮询 `~/.hermes/pan-cli/baidu-config/config.json`：

```bash
for i in $(seq 1 30); do
  if [ -s ~/.hermes/pan-cli/baidu-config/config.json ]; then
    BDUSS=$(python3 -c "import json;print(json.load(open('$HOME/.hermes/pan-cli/baidu-config/config.json'))['bduss'])")
    STOKEN=$(python3 -c "import json;print(json.load(open('$HOME/.hermes/pan-cli/baidu-config/config.json'))['stoken'])")
    BaiduPCS-Go login -bduss="$BDUSS" -stoken="$STOKEN" 2>&1
    break
  fi
  sleep 2
done
```

### 3. 验证结果

baidu-login 脚本只写 `~/.hermes/pan-cli/baidu-config/config.json`，不写 `~/.config/BaiduPCS-Go/pcs_config.json`。**必须显式喂 BDUSS/STOKEN 给 BaiduPCS-Go。**

```bash
BDUSS=$(python3 -c "import json;print(json.load(open('$HOME/.hermes/pan-cli/baidu-config/config.json'))['bduss'])")
STOKEN=$(python3 -c "import json;print(json.load(open('$HOME/.hermes/pan-cli/baidu-config/config.json'))['stoken'])")
BaiduPCS-Go login -bduss="$BDUSS" -stoken="$STOKEN"

BaiduPCS-Go who
BaiduPCS-Go quota
rm -f ~/.hermes/pan-cli/baidu-config/qrcode.png
```

## PikPak 登录

PikPak headless OAuth 不稳定。使用密码登录：

```bash
ppcli login --method password -u <邮箱> -p <密码>
ppcli account info -F json
```

详见 `pikpak-headless-oauth.md`。

## 115 登录

### 1. 检查现有登录

```bash
115cli userinfo
```

如果 `userinfo` 返回账号信息，直接结束。

### 2. 未登录再跑扫码脚本

```bash
/usr/bin/python3 ~/.hermes/skills/pan-manager/scripts/login_115_qr.py login
```

行为要点：
- 脚本会在 `~/.hermes/pan-cli/115-config/outbound/` 产出二维码文件
- 同时打印 `HERMES_MEDIA:/absolute/path`
- 二维码 TTL 约 60 秒，出码后立即发送

**发送后立刻轮询，不等用户：**

```bash
for i in $(seq 1 30); do
  result=$(115cli userinfo 2>&1)
  if echo "$result" | grep -q 'UserID:'; then
    echo "LOGIN_OK: $result"
    break
  fi
  sleep 2
done
```

### 3. 验证结果

```bash
115cli userinfo
```

## 重置全部登录

只在用户明确要求“清理/重置/重新登录”时执行。

```bash
rm -f ~/.hermes/pan-cli/quark-config/.env \
      ~/.hermes/pan-cli/quark-config/config.json \
      ~/.hermes/pan-cli/quark-config/cookies.json \
      ~/.hermes/pan-cli/quark-config/qrcode.png \
      ~/.hermes/pan-cli/bin/config.json

rm -f ~/.config/BaiduPCS-Go/pcs_config.json
~/.hermes/pan-cli/bin/ppcli logout
```

验证：

```bash
kuake user 2>&1
BaiduPCS-Go who 2>&1
ppcli account info -F json 2>&1
```

## 故障信号

| 现象 | 原因 | 处理 |
|------|------|------|
| `QR_READY` 后 `Target page ... closed` | PTY/超时杀浏览器 | 改用 background，不加 pty |
| 二维码文件存在但 Telegram 没图 | 发送路径问题 | 用最终回复 `MEDIA:` 或 Bot API |
| `kuake user` 报 `INIT_ERROR` | 未加载 wrapper 配置或 cookie 无效 | 确认调用 `kuake`，不要调用 `kuake-real` |
| `ls` 返回 31023 param error | v3.9.5 与百度 API 不兼容 | 升级到 v4.0.1，见 SKILL.md 常见陷阱 #9 |
