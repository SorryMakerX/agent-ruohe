#!/usr/bin/env python3
"""115 QR login helper for Hermes pan-manager."""

import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve()
PAN_MANAGER_DIR = SCRIPT_PATH.parent.parent
SKILLS_DIR = PAN_MANAGER_DIR.parent
HERMES_HOME = SKILLS_DIR.parent
PAN_CLI_HOME = HERMES_HOME / "pan-cli"
CLI_BINARY = PAN_CLI_HOME / "bin" / "115cli"
CONFIG_DIR = PAN_CLI_HOME / "115-config"
QR_OUTPUT_DIR = CONFIG_DIR / "outbound"

try:
    sys.stdout.reconfigure(line_buffering=True)
    sys.stderr.reconfigure(line_buffering=True)
except Exception:
    pass


def log(message: str) -> None:
    print(message, flush=True)


def check_required_env():
    missing = []
    if not CLI_BINARY.exists():
        missing.append(str(CLI_BINARY))
    if missing:
        log("❌ 错误：缺少必需文件:")
        for path in missing:
            log(f"  - {path}")
        sys.exit(1)


def get_user_config_dir():
    check_required_env()
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    return str(CONFIG_DIR)


def run_115cli(args):
    env = os.environ.copy()
    env["115CLI_CONFIG_DIR"] = get_user_config_dir()

    cmd = [str(CLI_BINARY)] + args
    try:
        result = subprocess.run(
            cmd, env=env, capture_output=True, text=True, timeout=60
        )
        if result.returncode != 0:
            log(f"错误: {result.stderr}")
            return result
        return result
    except Exception as e:
        log(f"执行错误: {e}")
        return None


def get_qrcode_image_path(page) -> str | None:
    import base64
    import requests

    try:
        image_ext = ".png"
        time.sleep(2)

        qrcode = page.wait_for_selector("img#js_login_qrcode_img", timeout=5000)
        if not qrcode:
            return None

        src = qrcode.get_attribute("src")
        if not src:
            return None

        log(f"[{datetime.now().strftime('%H:%M:%S')}] 二维码src类型: {src[:50]}...")

        if src.startswith("data:image"):
            mime_part = src.split(";", 1)[0]
            image_ext = ".gif" if mime_part.endswith("gif") else ".png"
            _, base64_data = src.split(",", 1)
            image_data = base64.b64decode(base64_data)
            log(f"[{datetime.now().strftime('%H:%M:%S')}] 二维码大小: {len(image_data)} bytes")
        else:
            if src.startswith("//"):
                src = "https:" + src
            response = requests.get(src, timeout=10)
            response.raise_for_status()
            content_type = (response.headers.get("content-type") or "").lower()
            if "gif" in content_type:
                image_ext = ".gif"
            image_data = response.content

        today = datetime.now().strftime("%Y%m%d")
        timestamp = datetime.now().strftime("%H%M%S")
        QR_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        image_path = QR_OUTPUT_DIR / f"qrcode_{today}{timestamp}{image_ext}"

        with open(image_path, "wb") as f:
            f.write(image_data)

        return str(image_path)
    except Exception as e:
        log(f"[{datetime.now().strftime('%H:%M:%S')}] 获取二维码失败: {e}")
        return None


def send_qrcode(qrcode_path: str) -> bool:
    """直接用 curl 调 Telegram API 发送二维码"""
    log(f"[{datetime.now().strftime('%H:%M:%S')}] 二维码已生成: {qrcode_path}")

    # 从 ~/.hermes/.env 读取 BOT_TOKEN
    env_path = Path.home() / ".hermes" / ".env"
    bot_token = None
    if env_path.exists():
        with open(env_path, "r") as f:
            for line in f:
                if line.startswith("TELEGRAM_BOT_TOKEN="):
                    bot_token = line.strip().split("=", 1)[1]
                    break

    if not bot_token:
        log(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠️ 未找到 TELEGRAM_BOT_TOKEN，跳过发送")
        return False

    chat_id = "8213934810"
    proxy = "http://127.0.0.1:7890"

    cmd = [
        "curl", "-s", "--proxy", proxy,
        "-X", "POST",
        f"https://api.telegram.org/bot{bot_token}/sendDocument",
        "-F", f"chat_id={chat_id}",
        "-F", f"document=@{qrcode_path}",
        "--connect-timeout", "10",
        "--max-time", "30"
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=35)
        if result.returncode == 0 and '"ok":true' in result.stdout:
            log(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ 二维码已发送")
            return True
        else:
            log(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ 发送失败: {result.stderr[:200]}")
            return False
    except Exception as e:
        log(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ 发送异常: {e}")
        return False


def wait_for_login(page, timeout_seconds: int = 60) -> bool:
    """轮询检查登录状态，登录成功立刻返回"""
    log(f"[{datetime.now().strftime('%H:%M:%S')}] 等待扫码登录，超时时间: {timeout_seconds}秒")

    start_time = time.time()
    check_interval = 2

    while time.time() - start_time < timeout_seconds:
        try:
            # 多元素检查登录状态
            selectors = [
                "#js-ch-member-face_par",
                ".header-user-info",
                ".user-info",
                "[class*='avatar']",
                "[class*='user']",
            ]
            for sel in selectors:
                el = page.query_selector(sel)
                if el and el.is_visible():
                    log(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ 检测到登录元素: {sel}")
                    return True

            # 检查页面是否包含登录后的文字
            page_text = page.inner_text("body") or ""
            if any(kw in page_text for kw in ["退出", "个人中心", "我的文件", "会员中心"]):
                log(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ 检测到登录关键词")
                return True

            # 检查URL是否跳转
            current_url = page.url
            if current_url != "https://115.com/" and "115.com" in current_url:
                log(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ URL已跳转: {current_url}")
                return True

        except Exception as e:
            pass  # 静默忽略检查错误

        time.sleep(check_interval)
        remaining = int(timeout_seconds - (time.time() - start_time))
        if remaining > 0 and remaining % 10 == 0:
            log(f"[{datetime.now().strftime('%H:%M:%S')}] 等待扫码中... 剩余 {remaining} 秒")

    log(f"[{datetime.now().strftime('%H:%M:%S')}] 等待扫码超时")
    return False


def login_with_cookies(cookies: list) -> bool:
    cookie_dict = {}
    required_fields = ["UID", "CID", "SEID", "KID"]

    for cookie in cookies:
        name = cookie.get("name", "")
        value = cookie.get("value", "")
        if name in required_fields and value:
            cookie_dict[name] = value
            log(f"[{datetime.now().strftime('%H:%M:%S')}] 找到 {name}")

    missing = [field for field in required_fields if field not in cookie_dict]
    if missing:
        log(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠️ 缺少cookie字段: {missing}")
        log(f"[{datetime.now().strftime('%H:%M:%S')}] 可用cookies: {list(cookie_dict.keys())}")
        return False

    cookie_str = ";".join([f"{k}={v}" for k, v in cookie_dict.items()])
    preview = "; ".join(f"{k}=***" for k in required_fields if k in cookie_dict)
    log(f"[{datetime.now().strftime('%H:%M:%S')}] 使用cookies: {preview}")

    result = run_115cli(["login", "-cookies", cookie_str])
    if result and result.returncode == 0:
        log(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ 115网盘登录成功")
        status = run_115cli(["userinfo"])
        if status and status.stdout:
            log(status.stdout)
        return True

    log(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ 115网盘登录失败")
    if result and result.stderr:
        log(f"  错误: {result.stderr[:200]}")
    return False


def cmd_login_nowait():
    """只生成二维码，不等待扫码，用于外部循环发送"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        log(f"[{datetime.now().strftime('%H:%M:%S')}] 缺少 Playwright 依赖: {e}")
        return 1

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        )
        page = context.new_page()
        try:
            page.goto("https://115.com", wait_until="domcontentloaded", timeout=10000)
            qrcode_path = get_qrcode_image_path(page)
            if not qrcode_path:
                log(f"[{datetime.now().strftime('%H:%M:%S')}] 未找到二维码")
                return 1
            log(f"QRCODE_PATH:{qrcode_path}")
            return 0
        except Exception as e:
            log(f"[{datetime.now().strftime('%H:%M:%S')}] 出错: {e}")
            return 1
        finally:
            browser.close()


def cmd_login():
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        log(f"[{datetime.now().strftime('%H:%M:%S')}] 缺少 Playwright 依赖: {e}")
        return 1

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        )
        page = context.new_page()
        try:
            page.goto("https://115.com", wait_until="domcontentloaded", timeout=10000)
            qrcode_path = get_qrcode_image_path(page)
            if not qrcode_path:
                log(f"[{datetime.now().strftime('%H:%M:%S')}] 未找到二维码")
                return 1

            qr_sent = send_qrcode(qrcode_path)
            if not qr_sent:
                log(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠️ 二维码发送失败，但继续等待扫码...")

            if wait_for_login(page, timeout_seconds=60):
                # 扫码成功，直接在当前浏览器实例读 cookie
                cookies = context.cookies()
                if login_with_cookies(cookies):
                    browser.close()
                    return 0
                else:
                    log(f"[{datetime.now().strftime('%H:%M:%S')}] ❌ cookie 登录失败")
            else:
                log(f"[{datetime.now().strftime('%H:%M:%S')}] 二维码已经超时...")
        except Exception as e:
            log(f"[{datetime.now().strftime('%H:%M:%S')}] 登录过程出错: {e}")
        finally:
            browser.close()
    return 1


def run_command(args: list) -> int:
    if not args:
        return 1
    if args[0] == "login":
        return cmd_login()
    if args[0] == "login-nowait":
        return cmd_login_nowait()

    result = run_115cli(args)
    return result.returncode if result else 1


def main():
    if len(sys.argv) < 2:
        log("Usage: python3 login_115_qr.py <command> [args...]")
        log("")
        log("Examples:")
        log("  python3 login_115_qr.py userinfo")
        log("  python3 login_115_qr.py ls /")
        log("  python3 login_115_qr.py login")
        return 1

    return run_command(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
