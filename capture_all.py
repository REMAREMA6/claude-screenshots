#!/home/lordwhitefire/piper/venv/bin/python3
"""
Screenshot all Claude.ai routes at all screen sizes.
Desktop: 1920x1080, Tablet: 768x1024, Mobile: 375x812
"""
import time, json, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = Path("/home/lordwhitefire/screenshots")
CDP_HOST = "127.0.0.1:9222"

VIEWPORTS = {
    "desktop": {"width": 1920, "height": 1080},
    "tablet":  {"width": 768,  "height": 1024},
    "mobile":  {"width": 375,  "height": 812},
}

ROUTES = [
    ("new-chat", "https://claude.ai/new"),
    ("projects", "https://claude.ai/projects"),
    ("library",  "https://claude.ai/library"),
    ("settings", "https://claude.ai/settings"),
    ("downloads","https://claude.ai/downloads"),
    ("pro",      "https://claude.ai/pro"),
    ("upgrade",  "https://claude.ai/upgrade"),
]

def ws_url():
    with urllib.request.urlopen(f"http://{CDP_HOST}/json/version", timeout=10) as r:
        return json.load(r)["webSocketDebuggerUrl"]

def main():
    ws = ws_url()
    print(f"Attaching to CDP: {ws}")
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
        if not target:
            print("No Claude tab found!")
            browser.close()
            return

        target.bring_to_front()
        time.sleep(1)

        for screen_name, vp in VIEWPORTS.items():
            target.set_viewport_size(vp)
            print(f"\n=== Viewport: {screen_name} ({vp['width']}x{vp['height']}) ===")
            time.sleep(1)
            for label, url in ROUTES:
                print(f"  Navigating to {url} ...", end=" ")
                try:
                    target.goto(url, wait_until="domcontentloaded", timeout=20000)
                    time.sleep(2.5)
                    out = BASE / screen_name / f"{label}.png"
                    target.screenshot(path=str(out), timeout=30000)
                    print(f"saved -> {out}")
                except Exception as e:
                    print(f"FAILED: {e}")

        browser.close()
        print("\nDone. All screenshots saved.")

if __name__ == "__main__":
    main()
