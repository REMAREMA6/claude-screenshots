#!/home/lordwhitefire/piper/venv/bin/python3
"""
Capture the currently loaded Claude.ai page at the given viewport via raw CDP.
Ensures device metrics override matches, captures fromSurface=false, verifies dims,
saves to screenshots/<viewport>/<route>.png, then clears override.
Usage: capture_page.py <viewport> <route-key>
"""
import asyncio, base64, json, struct, sys, urllib.request
import websockets

VIEWPORTS = {
    "desktop": (1920, 1080),
    "tablet": (768, 1024),
    "mobile": (375, 812),
}

async def send(ws, mid, method, params=None, timeout=30):
    await ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    while True:
        resp = await asyncio.wait_for(ws.recv(), timeout=timeout)
        d = json.loads(resp)
        if d.get("id") == mid:
            return d

async def main():
    vp_name, key = sys.argv[1], sys.argv[2]
    w, h = VIEWPORTS[vp_name]
    with urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=5) as r:
        tabs = json.load(r)
    t = [x for x in tabs if x.get("type") == "page" and x.get("url", "").startswith("https://claude.ai")][0]
    print("tab:", t["url"])
    async with websockets.connect(t["webSocketDebuggerUrl"], open_timeout=10, max_size=100*1024*1024) as ws:
        await send(ws, 1, "Page.bringToFront")
        await send(ws, 2, "Emulation.setDeviceMetricsOverride",
                   {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False})
        await asyncio.sleep(1.0)
        r = await send(ws, 3, "Page.captureScreenshot", {"format": "png", "fromSurface": False}, timeout=45)
        if "error" in r:
            print("ERR", r["error"])
        else:
            b = base64.b64decode(r["result"]["data"])
            cw, ch = struct.unpack(">II", b[16:24])
            print("captured dims:", cw, "x", ch)
            if (cw, ch) == (w, h):
                out = f"/home/lordwhitefire/screenshots/{vp_name}/{key}.png"
                open(out, "wb").write(b)
                print("saved", out)
            else:
                print("WRONG DIMS - not saved")
        await send(ws, 4, "Emulation.clearDeviceMetricsOverride")
        print("override cleared")

asyncio.run(main())
