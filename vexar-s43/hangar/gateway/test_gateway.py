"""End-to-end test of the hangar gateway with three simulated cars (no hardware, no internet).

  001  firmware v0.9, UDP link, frames streamed during readout (car_sim.py --udp 4211 --stream 1)
  002  firmware v0.7, WebSocket link       (car_sim.py 8103 8104)
  003  firmware v0.8 (counts on every fragment), UDP with 5 % loss    (car_sim.py --udp 4213 --loss 0.05): what a bad Wi-Fi spot does

For each car it drives like a remote driver over WebRTC data channels and checks: commands reach the car,
video arrives and is fresh, the driver cannot send race control or video settings, the gateway failsafe
(also over UDP, where the car drops packets with an old seq), the red flag, and the cost of the gateway hop
against talking to the car directly. Plus the token gate and one driver per car.
Lap timing: cars 001 and 003 (5 % loss both ways) pass the line every ~1.5 s with their own clocks; every crossing must
become exactly one lap, lap times and the times on the gateway's clock are compared with the real ones.
Writes test_results.json; exit 1 on any failed check.
"""
import asyncio, json, os, socket, struct, subprocess, sys, tempfile, time
import aiohttp, websockets
from aiortc import RTCPeerConnection, RTCSessionDescription

from assemble import Assembler
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp()
PY = sys.executable
CFG = os.path.join(HERE, "config.example.json")
cfg = json.load(open(CFG))
cfg["timing"] = {"min_lap_s": 1.0, "log": os.path.join(TMP, "laps.jsonl")}     # the simulated "laps" are 1.5 s
CFG = os.path.join(TMP, "config.json")
json.dump(cfg, open(CFG, "w"))
GW = "http://127.0.0.1:%d" % cfg["port"]
RC = "http://127.0.0.1:%d" % cfg["rc_port"]
H = {"X-Admin": cfg["admin_token"]}
KEY = 0x56583433
res, fails = {}, []


def check(name, ok, val=None):
    res[name] = {"ok": bool(ok), "value": val}
    if not ok:
        fails.append(name)


def pct(v, p):
    s = sorted(v)
    return round(s[min(len(s) - 1, int(p / 100 * len(s)))], 2) if s else None


async def status(http, car):
    st = await (await http.get(RC + "/rc/status", headers=H)).json()
    return next(c for c in st["cars"] if c["car"] == car)


async def token(http, car):
    return (await (await http.post(RC + "/rc/token", json={"car": car}, headers=H)).json())["token"]


async def connect(http, car, tok):
    pc = RTCPeerConnection()
    ctl = pc.createDataChannel("ctl", ordered=False, maxRetransmits=0)
    vid = pc.createDataChannel("vid", ordered=False, maxRetransmits=0)
    await pc.setLocalDescription(await pc.createOffer())
    r = await http.post(GW + "/offer", json={"sdp": pc.localDescription.sdp, "type": pc.localDescription.type, "car": car, "token": tok})
    if r.status != 200:
        await pc.close()
        return None, r.status, None, None
    await pc.setRemoteDescription(RTCSessionDescription(**await r.json()))
    for _ in range(250):
        if ctl.readyState == "open" and vid.readyState == "open":
            break
        await asyncio.sleep(0.02)
    return pc, 200, ctl, vid


def drive(seq, steer, thr):
    return bytes([1, seq & 255, (seq >> 8) & 255, steer & 255, thr & 255, 0])


async def baseline_ws(port):
    rtt = []
    async with websockets.connect("ws://127.0.0.1:%d/ctl" % port, compression=None) as ws:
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


def baseline_udp(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(0.2)
    s.sendto(b"\x10" + struct.pack("<I", KEY), ("127.0.0.1", port))
    rtt = []
    for _ in range(200):
        t = time.perf_counter()
        s.sendto(b"\x02" + struct.pack("<d", t), ("127.0.0.1", port))
        try:
            while True:
                d = s.recv(2048)
                if d[0] == 2:
                    rtt.append((time.perf_counter() - t) * 1000)
                    break
        except socket.timeout:
            pass
        time.sleep(0.01)
    s.close()
    return rtt


async def drive_car(http, car, base, label, loss=False):
    r = {}
    pc, st, ctl, vid = await connect(http, car, await token(http, car))
    check(label + "connected", st == 200 and ctl is not None and ctl.readyState == "open", st)
    if st != 200:
        return
    rtt, transit, frames = [], [], [0]

    @ctl.on("message")
    def on_ctl(m):
        if isinstance(m, bytes) and m[0] == 2:
            rtt.append((time.perf_counter() - struct.unpack("<d", m[1:9])[0]) * 1000)
        elif isinstance(m, bytes) and m[0] == 0x12:
            ctl.send(m)                          # what shim.js does

    def on_vid(m):
        frames[0] += 1
        i = m.find(b"VXT")
        if i > 0:
            transit.append(time.time() * 1000 - struct.unpack("<d", m[i + 3:i + 11])[0])

    vid.on("message", Assembler(on_vid))
    t0, seq = time.perf_counter(), 0
    while time.perf_counter() - t0 < 4.0:      # 4 s: a command every 8 ms, a ping every 24 ms
        seq += 1
        ctl.send(drive(seq, 40, 30))
        if seq % 3 == 0:
            ctl.send(b"\x02" + struct.pack("<d", time.perf_counter()))
        await asyncio.sleep(0.008)
    c = await status(http, car)
    fps = frames[0] / 4.0
    check(label + "commands_reach_car", c["cmd"] > 300, c["cmd"])
    check(label + "video_flows", fps > (20 if loss else 25), {"fps": round(fps, 1), "gateway_dropped": c["dropped"], "incomplete": c.get("incomplete_frames")})
    r.update({"direct_rtt_p50": pct(base, 50), "via_gateway_rtt_p50": pct(rtt, 50), "via_gateway_rtt_p95": pct(rtt, 95),
              "gateway_hop_added_p50": round(pct(rtt, 50) - pct(base, 50), 2) if rtt and base else None,
              "video_transit_p50": pct(transit, 50), "video_transit_p95": pct(transit, 95), "video_fps": round(fps, 1),
              "pings_answered": "%d/%d" % (len(rtt), seq // 3)})
    if not loss:
        check(label + "gateway_hop_under_5ms", r["gateway_hop_added_p50"] < 5, r["gateway_hop_added_p50"])
    check(label + "video_fresh_p95_under_10ms", pct(transit, 95) < 10, pct(transit, 95))
    if c["transport"] == "udp":
        check(label + "car_says_hello_fw", c["fw"] in ("0.8", "0.9"), c["fw"])

    b0 = c["blocked"]                            # the driver tries race control (RACE, right PIN) and video settings
    ctl.send(bytes([4, 4343 & 255, 4343 >> 8, 1, 2, 0]))
    ctl.send(bytes([3, 8, 8]))
    await asyncio.sleep(0.3)
    c = await status(http, car)
    check(label + "driver_cannot_send_rc_or_video", c["blocked"] - b0 == 2 and c["cls"] != "RACE", c["cls"])

    if not loss:
        for i in range(60):                      # drive again, then let go: neutral within 150 ms + one tick
            seq += 1
            ctl.send(drive(seq, 20, 20))
            await asyncio.sleep(0.008)
        n0 = (await status(http, car))["neutral"]
        await asyncio.sleep(0.10)
        n1 = (await status(http, car))["neutral"]
        await asyncio.sleep(0.12)
        n2 = (await status(http, car))["neutral"]
        check(label + "failsafe_neutral_after_150ms", n1 == n0 and n2 > n1, [n0, n1, n2])

        # stale seq: a packet overtaken on the unordered channel must not be applied
        s0 = (await status(http, car)).get("stale", 0)
        ctl.send(drive(seq + 5, 10, 10))
        await asyncio.sleep(0.02)
        ctl.send(drive(seq + 2, 99, 99))         # older than the one before it
        await asyncio.sleep(0.1)
        check(label + "reordered_command_dropped", (await status(http, car)).get("stale", 0) - s0 == 1)

    res[label + "latency_ms"] = r
    await pc.close()
    await asyncio.sleep(0.6)
    check(label + "driver_leaves_car_frees", not (await status(http, car))["driver"])


async def timing_check(http):
    d = await (await http.get(RC + "/rc/laps", headers=H)).json()
    check("laps_say_gateway", d["laps"] and all(x["source"] == "gateway" for x in d["laps"]), len(d["laps"]))
    check("laps_logged", len(open(cfg["timing"]["log"]).readlines()) >= len(d["laps"]))
    for car in ("001", "003"):
        true = [float(x) * 1000 for x in open(os.path.join(TMP, car))]
        laps = [x for x in d["laps"] if x["car"] == car]
        real = [b - a for a, b in zip(true, true[1:])]
        err = [abs(x["lap_ms"] - r) for x, r in zip(laps, real)]
        at = [abs(x["at_ms"] - t) for x, t in zip(laps, true[1:]) if x["at_ms"] is not None]
        check("timing_%s_no_lap_lost_or_double" % car, len(real) - len(laps) in (0, 1) and len(laps) > 8 and d["ignored"][car]["too_soon"] >= 2,
              [len(real), len(laps), d["ignored"][car]])
        check("timing_%s_lap_error_under_half_ms" % car, max(err) < 0.5, round(max(err), 3))
        check("timing_%s_shared_clock_under_2ms" % car, max(at[2:]) < 2, round(max(at[2:]), 3))
    await http.post(RC + "/rc/session", headers=H)
    check("new_session_clears_laps", not (await (await http.get(RC + "/rc/laps", headers=H)).json())["laps"])


async def tv_check(http, base):
    """The broadcast computer listens while a driver drives: it gets the pictures, and the driver notices nothing."""
    url, tok = "http://127.0.0.1:%d/tv?token=" % cfg["broadcast"]["port"], cfg["broadcast"]["token"]
    check("tv_bad_token_refused", (await http.get(url + "x")).status == 403)
    got = {"state": [], "cross": [], "frames": {}, "age": []}

    async def listen(n):
        async with http.ws_connect(url + tok, max_msg_size=0) as ws:
            await ws.send_bytes(bytes([1, 9, 0, 0, 100, 0]))           # a drive command from here must go nowhere
            async for m in ws:
                if n:
                    continue
                if m.type == aiohttp.WSMsgType.TEXT:
                    o = json.loads(m.data)
                    got[o["k"]].append(o)
                elif m.type == aiohttp.WSMsgType.BINARY:
                    k = m.data[0]
                    cid = m.data[1:1 + k].decode()
                    got["frames"][cid] = got["frames"].get(cid, 0) + 1
                    got["age"].append((time.monotonic() - struct.unpack("<d", m.data[1 + k:9 + k])[0]) * 1000)
                    check("tv_picture_is_jpeg", m.data[9 + k:11 + k] == b"\xff\xd8")
    ts = [asyncio.ensure_future(listen(n)) for n in range(2)]
    await asyncio.sleep(0.3)
    await http.post(RC + "/rc/flag", json={"yellow": "001"}, headers=H)
    await drive_car(http, "001", base, "udp_with_broadcast_")
    for t in ts:
        t.cancel()
    await http.post(RC + "/rc/flag", json={"yellow": None}, headers=H)
    check("tv_gets_pictures", got["frames"].get("001", 0) > 100, got["frames"])
    check("tv_picture_fresh_p95_under_20ms", pct(got["age"], 95) < 20, pct(got["age"], 95))
    check("tv_hears_crossings", len(got["cross"]) >= 3, len(got["cross"]))
    check("tv_sees_yellow_and_cars_not_stopped", got["state"][-1]["yellow"] == "001" and not got["state"][-1]["red"])


async def main():
    procs = [subprocess.Popen([PY, os.path.join(HERE, "car_sim.py"), "--udp", "4211", "--stream", "1", "--lap", "1.5", "--truth", os.path.join(TMP, "001")]),
             subprocess.Popen([PY, os.path.join(HERE, "car_sim.py"), "8103", "8104", "30"]),
             subprocess.Popen([PY, os.path.join(HERE, "car_sim.py"), "--udp", "4213", "--loss", "0.05", "--lap", "1.5", "--truth", os.path.join(TMP, "003")])]
    await asyncio.sleep(1.0)
    base_udp = baseline_udp(4211)
    base_ws = await baseline_ws(8103)
    await asyncio.sleep(2.2)                     # the sim forgets the test's HELLO (peer timeout 2 s)
    procs.append(subprocess.Popen([PY, os.path.join(HERE, "gateway.py"), CFG]))
    await asyncio.sleep(2.0)
    try:
        async with aiohttp.ClientSession() as http:
            page = await (await http.get(GW + "/drive")).text()
            check("page_is_car_page_with_shim", "ChannelSocket" in page and "connectCtl" in page, len(page))
            check("rc_api_needs_admin", (await http.get(RC + "/rc/status")).status == 403)
            _, st, _, _ = await connect(http, "001", "001.9999999999.bad")
            check("bad_token_refused", st == 403, st)
            pc, st, _, _ = await connect(http, "001", await token(http, "001"))
            _, st2, _, _ = await connect(http, "001", await token(http, "001"))
            check("second_driver_same_car_refused", st2 == 409, st2)
            await pc.close()
            await asyncio.sleep(0.6)

            await drive_car(http, "001", base_udp, "udp_")
            await drive_car(http, "002", base_ws, "ws_")
            await drive_car(http, "003", [], "udp_loss5_", loss=True)

            await tv_check(http, base_udp)

            await http.post(RC + "/rc/flag", json={"red": True}, headers=H)   # red flag, no driver needed
            n0 = [(await status(http, c))["neutral"] for c in ("001", "002")]
            await asyncio.sleep(0.3)
            n1 = [(await status(http, c))["neutral"] for c in ("001", "002")]
            check("red_flag_holds_every_car", all(b - a >= 10 for a, b in zip(n0, n1)), [n0, n1])
            await http.post(RC + "/rc/flag", json={"red": False}, headers=H)

            await http.post(RC + "/rc/class", json={"car": "001", "cls": 1}, headers=H)
            await asyncio.sleep(0.4)
            check("race_control_sets_class_over_udp", (await status(http, "001"))["cls"] == "PRO")
            await timing_check(http)
    finally:
        for p in procs:
            p.terminate()
    res["failed"] = fails
    res["_run"] = "%s, localhost, cars 001 UDP v0.9 streamed / 002 WS / 003 UDP v0.8 5%% loss, simulated" % time.strftime("%Y-%m-%d")
    json.dump(res, open(os.path.join(HERE, "test_results.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if "latency" in k or k == "failed"}, indent=1))
    sys.exit(1 if fails else 0)


asyncio.run(main())
