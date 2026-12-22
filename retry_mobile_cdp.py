#!/home/lordwhitefire/piper/venv/bin/python3
"""
Screenshot downloads and upgrade at mobile using CDP directly (bypasses Playwright font wait).
"""
import time, base64, json, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path("/home/lordwhitefire/screenshots")
CDP_HOST = "127.0.0.1:9222"

def ws_url():
    with urllib.request.urlopen(f"http://{CDP_HOST}/json/version", timeout=10) as r:
        return json.load(r)["webSocketDebuggerUrl"]

ROUTES = [
    ("downloads", "https://claude.ai/downloads"),
    ("upgrade", "https://claude.ai/upgrade"),
]

def main():
    ws = ws_url()
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(ws)
        target = None
        for ctx in browser.contexts:
            for p in ctx.pages:
                try:
                    if p.url.startswith("https://claude.ai"):
                        target = p
                        break
                except Exception:
                    pass
            if target:
                break
        target.bring_to_front()
        target.set_viewport_size({"width": 375, "height": 812})
        cdp = target.context.new_cdp_session(target)
        for label, url in ROUTES:
            print(f"  Navigating to {url} ...", end=" ")
            try:
                target.goto(url, wait_until="commit", timeout=30000)
                time.sleep(2)
                result = cdp.send("Page.captureScreenshot", {"format": "png", "quality": 90})
                out = BASE / "mobile" / f"{label}.png"
                out.write_bytes(base64.b64decode(result["data"]))
                print(f"saved -> {out}")
            except Exception as e:
                print(f"FAILED: {e}")
        cdp.detach()
        browser.close()

if __name__ == "__main__":
    main()
