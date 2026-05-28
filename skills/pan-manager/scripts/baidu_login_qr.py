#!/usr/bin/env python3
"""
百度网盘扫码登录
Playwright headless → 截取二维码 → 用户扫码 → 提取 BDUSS+STOKEN → 喂给 BaiduPCS-Go

Playwright 路径从 ~/.hermes/pan-cli/playwright.env 读取。

输出: LOGIN_ALREADY | QR_READY:<path> | LOGIN_OK | LOGIN_TIMEOUT
"""

import sys, os, json, subprocess, asyncio, time

# 从 playwright.env 读取 Python/Playwright 路径
ENV_FILE_PW = os.path.expanduser("~/.hermes/pan-cli/playwright.env")
_pw_env = {}
if os.path.exists(ENV_FILE_PW):
    with open(ENV_FILE_PW) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                _pw_env[k] = v

SITE_PACKAGES = _pw_env.get('PLAYWRIGHT_SITE_PACKAGES', '')
if SITE_PACKAGES and SITE_PACKAGES not in sys.path:
    sys.path.insert(0, SITE_PACKAGES)

# 必须在 import playwright 之前设置浏览器路径
_browsers_path = _pw_env.get('PLAYWRIGHT_BROWSERS_PATH', '')
if _browsers_path:
    os.environ['PLAYWRIGHT_BROWSERS_PATH'] = _browsers_path

from playwright.async_api import async_playwright

CONFIG_DIR = os.path.expanduser("~/.hermes/pan-cli/baidu-config")
os.makedirs(CONFIG_DIR, exist_ok=True)
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
QR_FILE = os.path.join(CONFIG_DIR, "qrcode.png")

BAIDUPCS_BIN = os.path.expanduser("~/.hermes/pan-cli/bin/BaiduPCS-Go")


def flush(msg):
    print(msg, flush=True)


def check_logged_in():
    """用 BaiduPCS-Go who 检测是否已登录（只读，不会触发交互）"""
    if not os.path.exists(CONFIG_FILE):
        return False
    try:
        with open(CONFIG_FILE) as f:
            cfg = json.load(f)
        bduss = cfg.get('bduss', '')
        stoken = cfg.get('stoken', '')
        if not bduss:
            return False
        # 先用 who 验证（只读，不会触发交互式密码提示）
        result = subprocess.run([BAIDUPCS_BIN, 'who'], capture_output=True, text=True, timeout=15)
        if result.returncode == 0 and ('uid' in result.stdout.lower() or '用户名' in result.stdout or 'nickname' in result.stdout.lower()):
            # 提取昵称
            nick = 'unknown'
            for line in result.stdout.split('\n'):
                if '用户名' in line or 'nickname' in line:
                    nick = line.split(':')[-1].strip()
                    break
            flush(f"LOGIN_ALREADY:{nick}")
            return True
        # who 失败则尝试 login 注册（只有 who 不认已保存的 BDUSS 时才需要）
        if not stoken:
            return False
        args = [BAIDUPCS_BIN, 'login', f'-bduss={bduss}', f'-stoken={stoken}']
        result2 = subprocess.run(args, capture_output=True, text=True, timeout=15)
        if result2.returncode == 0 and ('成功' in result2.stdout or '已经登录' in result2.stdout):
            r3 = subprocess.run([BAIDUPCS_BIN, 'who'], capture_output=True, text=True, timeout=10)
            nick = 'unknown'
            for line in r3.stdout.split('\n'):
                if '用户名' in line or 'nickname' in line:
                    nick = line.split(':')[-1].strip()
                    break
            flush(f"LOGIN_ALREADY:{nick}")
            return True
    except Exception:
        pass
    return False


async def do_login():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        ctx = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await ctx.new_page()

        # 打开百度网盘首页
        await page.goto("https://pan.baidu.com/", wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(3)

        # 点击「去登录」— 多 selector 容错
        login_btn = None
        for sel in ['text=去登录', 'text=登录', '.login-btn', '[class*="login-btn"]', 'a[href*="login"]']:
            try:
                login_btn = await page.wait_for_selector(sel, timeout=3000)
                if login_btn:
                    break
            except:
                continue
        if login_btn:
            await login_btn.click()
            await asyncio.sleep(3)

        # 截取二维码 — 多 selector 容错，兜底全页截图
        qr_el = None
        for sel in ['img.tang-pass-qrcode-img', 'img[alt*="二维码"]', 'img[alt*="QR"]', 'img[src*="qrcode"]', '.qrcode img', '[class*="qrcode"] img', '[class*="qr-code"] img']:
            try:
                await page.wait_for_selector(sel, timeout=5000)
                qr_el = await page.query_selector(sel)
                if qr_el:
                    break
            except:
                continue
        if qr_el:
            await qr_el.screenshot(path=QR_FILE)
        else:
            # 兜底：全页截图
            await page.screenshot(path=QR_FILE)
        flush(f"QR_READY:{QR_FILE}")

        # 轮询 BDUSS Cookie — 扫码成功后百度会设置
        for _ in range(90):  # 3 分钟
            await asyncio.sleep(2)
            cookies = await ctx.cookies()
            bduss = stoken = ''
            for c in cookies:
                if c['name'] == 'BDUSS':
                    bduss = c['value']
                elif c['name'] == 'STOKEN':
                    stoken = c['value']

            if bduss:
                # 保存配置
                with open(CONFIG_FILE, 'w') as f:
                    json.dump({'bduss': bduss, 'stoken': stoken}, f, indent=2)

                # 喂给 BaiduPCS-Go
                args = [BAIDUPCS_BIN, 'login', f'-bduss={bduss}']
                if stoken:
                    args.append(f'-stoken={stoken}')
                subprocess.run(args, capture_output=True, text=True, timeout=15)

                flush(f"LOGIN_OK:{bduss[:20]}...")
                break
        else:
            flush("LOGIN_TIMEOUT")

        await browser.close()


if __name__ == "__main__":
    if not check_logged_in():
        sys.exit(asyncio.run(do_login()))
