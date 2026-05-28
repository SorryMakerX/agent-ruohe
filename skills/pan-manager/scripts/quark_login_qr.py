#!/usr/bin/env python3
"""
夸克网盘登录 — 终端扫码版
1. 检测已登录 → LOGIN_ALREADY，立即退出
2. 否则 → Playwright headless 截图二维码 → 轮询 Cookie
输出: LOGIN_ALREADY | QR_READY:<path> | LOGIN_OK | LOGIN_TIMEOUT

Playwright 路径从 ~/.hermes/pan-cli/playwright.env 读取。
"""

import sys
import os
import json
import subprocess
import asyncio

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

CONFIG_DIR = os.path.expanduser("~/.hermes/pan-cli/quark-config")
COOKIE_FILE = os.path.join(CONFIG_DIR, "cookies.json")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
ENV_FILE = os.path.join(CONFIG_DIR, ".env")
QR_FILE = os.path.join(CONFIG_DIR, "qrcode.png")

KUAKU_BIN = os.path.expanduser("~/.hermes/pan-cli/bin/kuake")


def flush(msg):
    print(msg, flush=True)


def check_logged_in():
    """检测是否已登录 — 通过 kuake user 验证"""
    env_file = ENV_FILE
    if not os.path.exists(env_file):
        return False
    # 加载 .env
    env = {}
    with open(env_file) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1)
                env[k] = v
    pus = env.get('KUAKE_PUS', '')
    puus = env.get('KUAKE_PUUS', '')
    if not pus or not puus:
        return False
    try:
        result = subprocess.run(
            [KUAKU_BIN, 'user'],
            env={**os.environ, 'KUAKE_PUS': pus, 'KUAKE_PUUS': puus},
            capture_output=True, text=True, timeout=10
        )
        data = json.loads(result.stdout)
        if data.get('success') and data.get('code') == 'OK':
            flush(f"LOGIN_ALREADY:{data['data']['nickname']}")
            return True
    except Exception:
        pass
    return False


async def do_login():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        await page.goto("https://pan.quark.cn/", wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2)

        # 截取二维码 — 多 selector 容错，兜底全页截图
        qr_el = None
        for sel in ['.qrcode-display canvas', '.scan-area canvas', '.qrcode-display', '.scan-area', '.qrcode-container', 'canvas', 'img[alt*="二维码"]', 'img[alt*="QR"]']:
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

        logged_in = False
        for _ in range(90):  # 3分钟
            await asyncio.sleep(2)
            cookies = await context.cookies()
            pus = puus = None
            for c in cookies:
                if c["name"] == "__pus": pus = c["value"]
                elif c["name"] == "__puus": puus = c["value"]

            if pus and puus:
                logged_in = True
                os.makedirs(CONFIG_DIR, exist_ok=True)
                with open(CONFIG_FILE, 'w') as f:
                    json.dump({"cookie": f"__pus={pus}; __puus={puus}", "pus": pus, "puus": puus}, f, indent=2)
                with open(COOKIE_FILE, 'w') as f:
                    json.dump({"__pus": pus, "__puus": puus}, f, indent=2)
                with open(ENV_FILE, 'w') as f:
                    f.write(f"KUAKE_PUS={pus}\nKUAKE_PUUS={puus}\n")
                os.environ["KUAKE_PUS"] = pus
                os.environ["KUAKE_PUUS"] = puus

                # 获取昵称
                try:
                    r = subprocess.run(
                        [KUAKU_BIN, 'user'],
                        env={**os.environ, 'KUAKE_PUS': pus, 'KUAKE_PUUS': puus},
                        capture_output=True, text=True, timeout=10
                    )
                    d = json.loads(r.stdout)
                    nick = d.get('data', {}).get('nickname', 'unknown')
                except Exception:
                    nick = 'unknown'

                flush(f"LOGIN_OK:{nick}")
                break

        if not logged_in:
            flush("LOGIN_TIMEOUT")

        # browser.close() triggers EPIPE in Playwright's Node pipe transport
        # when the parent process stdout is already disconnected (terminal tool
        # or background mode). The crash is cosmetic — cookie already saved.
        # Swallow all errors so the script exits clean.
        try:
            await browser.close()
        except Exception:
            pass
    return 0 if logged_in else 1


if __name__ == "__main__":
    if not check_logged_in():
        sys.exit(asyncio.run(do_login()))
