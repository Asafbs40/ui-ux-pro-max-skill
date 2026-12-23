"""End-to-end test of the hangar gateway with two simulated cars (no hardware, no internet).

Starts car_sim x2 and the gateway, then drives car 001 like a remote driver over WebRTC data channels and
checks: the token gate, one driver per car, commands reach the car, video arrives and is fresh, the driver
cannot send race control or video settings, the gateway failsafe, the red flag, and what the gateway hop
costs against talking to the car directly. Prints a JSON report; exit 1 on any failed check.
"""
import asyncio, json, os, struct, subprocess, sys, time
import aiohttp, websockets
from aiortc import RTCPeerConnection, RTCSessionDescription

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
CFG = os.path.join(HERE, "config.example.json")
cfg = json.load(open(CFG))
GW = "http://127.0.0.1:%d" % cfg["port"]
RC = "http://127.0.0.1:%d" % cfg["rc_port"]
H = {"X-Admin": cfg["admin_token"]}
res, fails = {}, []


def check(name, ok, val=None):
    res[name] = {"ok": bool(ok), "value": val}
    if not ok:
        fails.append(name)


def pct(v, p):
    s = sorted(v)
    return round(s[min(len(s) - 1, int(p / 100 * len(s)))], 2) if s else None


async def connect(http, car, token):
    pc = RTCPeerConnection()
    ctl = pc.createDataChannel("ctl", ordered=False, maxRetransmits=0)
    vid = pc.createDataChannel("vid", ordered=False, maxRetransmits=0)
    await pc.setLocalDescription(await pc.createOffer())
    r = await http.post(GW + "/offer", json={"sdp": pc.localDescription.sdp, "type": pc.localDescription.type, "car": car, "token": token})
    if r.status != 200:
        await pc.close()
        return None, r.status, None, None
    await pc.setRemoteDescription(RTCSessionDescription(**await r.json()))
    for _ in range(200):
        if ctl.readyState == "open" and vid.readyState == "open":
            break
        await asyncio.sleep(0.02)
    return pc, 200, ctl, vid


def drive(seq, steer, thr):
    return bytes([1, seq & 255, seq >> 8, steer & 255, thr & 255, 0])


async def direct_baseline():
    """Ping the car sim straight over its WebSocket: what the gateway hop is compared against."""
    rtt = []
    async with websockets.connect("ws://127.0.0.1:8101/ctl", compression=None) as ws:
        for _ in range(200):
            t = time.perf_counter()
            await ws.send(b"\x02" + struct.pack("<d", t))
            while True:
                m = await ws.recv()
                if isinstance(m, bytes) and m[0] == 2:
                    break
            rtt.append((time.perf_counter() - t) * 1000)
            await asyncio.sleep(0.01)
    return rtt


async def main():
    procs = [subprocess.Popen([PY, os.path.join(HERE, "car_sim.py"), "8101", "8102", "30"]),
             subprocess.Popen([PY, os.path.join(HERE, "car_sim.py"), "8103", "8104", "30"])]
    await asyncio.sleep(1.0)
    base = await direct_baseline()          # before the gateway holds the sim's one control socket
    procs.append(subprocess.Popen([PY, os.path.join(HERE, "gateway.py"), CFG]))
    await asyncio.sleep(2.0)
    try:
        async with aiohttp.ClientSession() as http:
            page = await (await http.get(GW + "/drive")).text()
            check("page_is_car_page_with_shim", "ChannelSocket" in page and "connectCtl" in page, len(page))

            pc, st, _, _ = await connect(http, "001", "001.9999999999.bad")
            check("bad_token_refused", st == 403, st)
            tok = (await (await http.post(RC + "/rc/token", json={"car": "001"}, headers=H)).json())["token"]
            check("rc_api_needs_admin", (await http.get(RC + "/rc/status")).status == 403)

            pc, st, ctl, vid = await connect(http, "001", tok)
            check("driver_connected", st == 200 and ctl is not None and ctl.readyState == "open", st)
            tok2 = (await (await http.post(RC + "/rc/token", json={"car": "001"}, headers=H)).json())["token"]
            _, st2, _, _ = await connect(http, "001", tok2)
            check("second_driver_same_car_refused", st2 == 409, st2)

            rtt, transit, frames, gwping = [], [], [0], [0]

            @ctl.on("message")
            def on_ctl(m):
                if isinstance(m, bytes) and m[0] == 2:
                    rtt.append((time.perf_counter() - struct.unpack("<d", m[1:9])[0]) * 1000)
                elif isinstance(m, bytes) and m[0] == 0x12:
                    gwping[0] += 1
                    ctl.send(m)                  # what shim.js does

            @vid.on("message")
            def on_vid(m):
                frames[0] += 1
                i = m.find(b"VXT")
                if i > 0:
                    transit.append(time.time() * 1000 - struct.unpack("<d", m[i + 3:i + 11])[0])

            # drive 4 s: a command every 8 ms, a ping every 20 ms
            t0, seq = time.perf_counter(), 0
            while time.perf_counter() - t0 < 4.0:
                seq += 1
                ctl.send(drive(seq, 40, 30))
                if seq % 3 == 0:
                    ctl.send(b"\x02" + struct.pack("<d", time.perf_counter()))
                await asyncio.sleep(0.008)
            st = await (await http.get(RC + "/rc/status", headers=H)).json()
            c1 = st["cars"][0]
            check("commands_reach_car", c1["cmd"] > 300, c1["cmd"])
            check("video_flows", frames[0] > 100, {"frames": frames[0], "gateway_dropped": c1["dropped"]})
            check("gateway_measures_driver_rtt", c1["internet_rtt_p50"] is not None and gwping[0] >= 5, c1["internet_rtt_p50"])
            res["latency_ms"] = {"direct_ws_rtt_p50": pct(base, 50), "direct_ws_rtt_p95": pct(base, 95),
                                 "via_gateway_rtt_p50": pct(rtt, 50), "via_gateway_rtt_p95": pct(rtt, 95),
                                 "gateway_hop_added_p50": round(pct(rtt, 50) - pct(base, 50), 2),
                                 "video_transit_p50": pct(transit, 50), "video_transit_p95": pct(transit, 95)}
            check("gateway_hop_under_5ms_p50", res["latency_ms"]["gateway_hop_added_p50"] < 5, res["latency_ms"]["gateway_hop_added_p50"])
            check("video_transit_under_10ms_p95", pct(transit, 95) < 10, pct(transit, 95))

            # the driver tries race control (speed class RACE with the right PIN) and video settings
            b0 = c1["blocked"]
            ctl.send(bytes([4, 4343 & 255, 4343 >> 8, 1, 2, 0]))
            ctl.send(bytes([3, 8, 8]))
            await asyncio.sleep(0.3)
            st = await (await http.get(RC + "/rc/status", headers=H)).json()
            check("driver_cannot_send_race_control_or_video", st["cars"][0]["blocked"] - b0 == 2 and st["cars"][0]["cls"] == "ROOKIE",
                  st["cars"][0]["cls"])

            # gateway failsafe: stop commanding, neutral must start within 150 ms (+ one 20 ms tick)
            for i in range(60):                  # drive again, then let go
                ctl.send(drive(seq + i, 20, 20))
                await asyncio.sleep(0.008)
            n0 = (await (await http.get(RC + "/rc/status", headers=H)).json())["cars"][0]["neutral"]
            await asyncio.sleep(0.10)
            n1 = (await (await http.get(RC + "/rc/status", headers=H)).json())["cars"][0]["neutral"]
            await asyncio.sleep(0.12)
            n2 = (await (await http.get(RC + "/rc/status", headers=H)).json())["cars"][0]["neutral"]
            check("failsafe_neutral_after_150ms", n1 == n0 and n2 > n1, [n0, n1, n2])

            # red flag: driver commands are ignored, the car gets neutral
            await http.post(RC + "/rc/flag", json={"red": True}, headers=H)
            c0 = (await (await http.get(RC + "/rc/status", headers=H)).json())["cars"][0]
            for i in range(30):
                ctl.send(drive(seq + i, 100, 100))
                await asyncio.sleep(0.01)
            c1 = (await (await http.get(RC + "/rc/status", headers=H)).json())["cars"][0]
            check("red_flag_freezes", c1["neutral"] - c0["neutral"] >= 10, c1["neutral"] - c0["neutral"])
            await http.post(RC + "/rc/flag", json={"red": False}, headers=H)

            # race control sets the class (with the PIN the gateway holds)
            await http.post(RC + "/rc/class", json={"car": "001", "cls": 1}, headers=H)
            await asyncio.sleep(1.2)
            check("race_control_sets_class", (await (await http.get(RC + "/rc/status", headers=H)).json())["cars"][0]["cls"] == "PRO")

            await pc.close()
            await asyncio.sleep(0.5)
            check("driver_leaves_car_frees", not (await (await http.get(RC + "/rc/status", headers=H)).json())["cars"][0]["driver"])
    finally:
        for p in procs:
            p.terminate()
    res["failed"] = fails
    print(json.dumps(res, indent=1))
    sys.exit(1 if fails else 0)


asyncio.run(main())
