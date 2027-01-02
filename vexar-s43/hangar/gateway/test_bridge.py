"""python test_bridge.py        the bridge against a pretend gateway and a pretend VEXAR Control (2 s)"""
import asyncio, os, tempfile
import aiohttp
from aiohttp import web
from control_bridge import Bridge

G = {"laps": [], "red": False, "sessions": 0, "calls": []}
C = {"down": False, "stop": False, "session": None, "got": [], "bad_key": 0}


def lap(car, n, ms):
    return {"car": car, "lap": n, "lap_ms": ms, "at_ms": n * ms, "clock_error_ms": .4, "source": "gateway"}


async def g(req):
    assert req.headers["X-Admin"] == "adm"
    p = req.path
    G["calls"].append((req.method, p))
    if p == "/rc/status":
        return web.json_response({"red_flag": G["red"], "video": {}, "cars": [{"car": "001", "driver": True, "car_link": True, "fw": "0.12", "fps": 29, "bat": 3.95, "rssi": "x", "internet_rtt_p50": 41.2}]})
    if p == "/rc/laps":
        return web.json_response({"laps": G["laps"]})
    if p == "/rc/flag":
        assert await req.json() == {"red": True}
        G["red"] = True
    if p == "/rc/session":
        G["sessions"] += 1
        G["laps"] = []
    return web.json_response({"ok": True})


async def c(req):
    if C["down"]:
        raise web.HTTPServiceUnavailable()
    if req.headers.get("Authorization") != "Bearer k":
        raise web.HTTPUnauthorized()
    o = await req.json()
    C["got"].append(o)
    return web.json_response({"ok": True, "accepted": [x["uid"] for x in o["laps"]], "stop": C["stop"], "session": C["session"]})


async def main():
    ap = web.Application()
    ap.add_routes([web.route("*", "/rc/{x}", g), web.post("/api/public/hangar", c)])
    r = web.AppRunner(ap)
    await r.setup()
    await web.TCPSite(r, "127.0.0.1", 8790).start()
    keep = os.path.join(tempfile.mkdtemp(), "k.jsonl")
    cfg = {"control": "http://127.0.0.1:8790", "key": "k", "rc": "http://127.0.0.1:8790", "admin_token": "adm", "keep": keep}
    async with aiohttp.ClientSession() as http:
        b = Bridge(cfg, http)
        G["laps"] = [lap("001", 1, 31000)]
        await b.once()
        assert C["got"][-1]["laps"] == [] and G["sessions"] == 0; print("ok laps outside a heat are not sent")
        assert C["got"][-1]["cars"][0] == {"id": "001", "driver": True, "link": True, "fw": "0.12", "fps": 29, "battery_v": 3.95, "rssi": None, "rtt_p50": 41.2, "rtt_p95": None}; print("ok car health")
        C["session"] = {"id": "h1", "state": "running"}
        await b.once(); await b.once()
        assert G["sessions"] == 1; print("ok a heat starts the count once")
        G["laps"] = [lap("001", 1, 31000)]; C["down"] = True
        for _ in range(2):
            try:
                await b.once(); assert False
            except RuntimeError:
                pass
        b2 = Bridge(cfg, http)                            # the computer restarted while the internet was down
        assert list(b2.wait) == ["h1:001:1"]; print("ok laps survive no internet and a restart")
        C["down"] = False
        await b2.once(); assert C["got"][-1]["laps"][0]["lap_ms"] == 31000 and not b2.wait and not Bridge(cfg, http).wait; print("ok sent later, once")
        C["stop"] = True
        await b2.once(); assert G["red"]
        G["red"] = False                                  # lifted beside the track
        await b2.once(); assert not G["red"]; print("ok a red flag stops the cars, and the cloud cannot hold or lift it")
        C["stop"] = False
        await b2.once(); assert not any(x == ("POST", "/rc/class") or x == ("POST", "/rc/token") for x in G["calls"]); print("ok nothing else is ever asked of the gateway")
        try:
            await Bridge({**cfg, "key": "no"}, http).once(); assert False
        except RuntimeError as e:
            assert "401" in str(e); print("ok wrong key")
    await r.cleanup()
    print("all passed")

asyncio.run(main())
