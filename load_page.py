#!/home/lordwhitefire/piper/venv/bin/python3
"""
Load a Claude.ai route in the existing Chrome tab at a given viewport (raw CDP).
Applies device metrics override so the page stays at that size for review,
waits for load event, then STOPS for user confirmation. Does not screenshot.
Usage: load_page.py <viewport> <route-key>
  viewport: desktop | tablet | mobile
"""
import asyncio, json, sys, urllib.request
import websockets

VIEWPORTS = {
    "desktop": (1920, 1080),
    "tablet": (768, 1024),
    "mobile": (375, 812),
}

ROUTES = {
    "new-chat": "https://claude.ai/new",
    "projects": "https://claude.ai/projects",
    "library": "https://claude.ai/library",
    "settings": "https://claude.ai/settings",
    "downloads": "https://claude.ai/downloads",
    "upgrade": "https://claude.ai/upgrade?feature=code",
}

async def main():
    vp_name, key = sys.argv[1], sys.argv[2]
    w, h = VIEWPORTS[vp_name]
    url = ROUTES[key]
    with urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=5) as r:
        tabs = json.load(r)
    t = [x for x in tabs if x.get("type") == "page" and x.get("url", "").startswith("https://claude.ai")][0]
    async with websockets.connect(t["webSocketDebuggerUrl"], open_timeout=10, max_size=100*1024*1024) as ws:
        async def send(mid, method, params=None):
            await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            return mid
        await send(1, "Page.enable")
        await send(2, "Page.bringToFront")
        await send(3, "Emulation.setDeviceMetricsOverride",
                   {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False})
        await asyncio.sleep(0.5)
        await send(4, "Page.navigate", {"url": url})
        loaded = False
        try:
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=30)
                d = json.loads(raw)
                if d.get("method") == "Page.loadEventFired":
                    loaded = True
                    break
        except asyncio.TimeoutError:
            pass
        await asyncio.sleep(2)
        print(f"LOADED: {vp_name}/{key} -> {url} ({w}x{h}, load event: {loaded}) - WAITING FOR YOUR CONFIRMATION")

asyncio.run(main())
