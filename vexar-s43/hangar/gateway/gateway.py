"""VEXAR hangar pit gateway: a driver at home drives a car in the hangar.

    phone/PC browser --(internet, WebRTC data channels, UDP)--> gateway --(hangar Wi-Fi, the car's own
    WebSockets /ctl and :81/video)--> VEXAR S-43

The car firmware is unchanged (v0.7): it joins the hangar Wi-Fi as a station (STA_SSID) and serves the same
/ctl and /video sockets it serves a phone on its own access point. The driver gets the car's own driving page
(firmware/vexar_car/web.h, read at start) with shim.js in front of it, which swaps those two sockets for
WebRTC data channels to this gateway.

Latency rules (CLAUDE.md: latency is the only criterion):
  * driver <-> gateway: unordered data channels with no retransmission. A lost command or frame is dropped,
    the next one is never held behind it (TCP over a home link would do exactly that).
  * a command is forwarded the moment it arrives; nothing is batched or ticked.
  * video: newest frame wins. A frame is sent only if the channel's send buffer is empty; otherwise it is
    dropped, so a slow link loses frames instead of building a queue of old ones.
Fairness and safety (never traded):
  * the driver can send only drive (0x01) and ping (0x02). Video settings (0x03) and race control (0x04,
    with the car's PIN) come from the gateway / race control only: every car in a heat runs the same video.
  * gateway failsafe: no driver command for FAILSAFE_MS (150) -> neutral commands to the car. The car's own
    250 ms failsafe stays underneath for when the gateway or the Wi-Fi fails.
  * red flag: race control freezes every car at once (neutral, lights on) until it is lifted.
  * one driver per car, admitted only with a token race control signed for that car and that slot.
  * the gateway measures every driver's internet round trip (0x12 pings) so heats keep the 20 ms band.

Run:  python gateway.py config.json      (see config.example.json; race control API on 127.0.0.1 only)
"""
import asyncio
import hashlib
import hmac
import json
import os
import re
import socket
import struct
import sys
import time

from aiohttp import web
from aiortc import RTCPeerConnection, RTCSessionDescription
import websockets

HERE = os.path.dirname(os.path.abspath(__file__))
WEB_H = os.path.join(HERE, "..", "..", "firmware", "vexar_car", "web.h")
FAILSAFE_MS = 150             # gateway failsafe; the car's own is 250
NEUTRAL_EVERY_MS = 20         # while in failsafe or red flag, a neutral command this often (the car's heartbeat)
VIDEO_MAX_BUFFERED = 0        # bytes allowed waiting in the video channel before a new frame is dropped
GW_PING_MS = 500              # internet-leg ping to each driver
SETUP_GRACE_MS = 8000         # a new driver has this long to open the channels before the car is freed
DRIVER_GONE_MS = 2000         # no command at all for this long (the page sends one every 20 ms): free the car
FRAMESIZE = {"QVGA": 5, "HVGA": 7, "VGA": 8}   # esp32-camera framesize_t values the firmware accepts


def now_ms():
    return time.monotonic() * 1000.0


def driving_page():
    """The car's own page from web.h, with the shim in front of its script."""
    src = open(WEB_H, encoding="utf-8").read()
    html = re.search(r'R"HTML\((.*)\)HTML"', src, re.S).group(1)
    shim = open(os.path.join(HERE, "shim.js"), encoding="utf-8").read()
    return html.replace("<script>", "<script>" + shim + "</script><script>", 1)


def sign(secret, car, exp):
    return hmac.new(secret.encode(), ("%s.%d" % (car, exp)).encode(), hashlib.sha256).hexdigest()[:32]


def make_token(secret, car, minutes=10):
    """Race control issues this for one car and one slot: '<car>.<expiry unix>.<sig>'."""
    exp = int(time.time()) + 60 * minutes
    return "%s.%d.%s" % (car, exp, sign(secret, car, exp))


def check_token(secret, car, token):
    try:
        c, exp, sig = token.split(".")
        exp = int(exp)
    except ValueError:
        return False
    return c == car and exp > time.time() and hmac.compare_digest(sig, sign(secret, car, exp))


def pct(v, p):
    if not v:
        return None
    s = sorted(v)
    return round(s[min(len(s) - 1, int(p / 100 * len(s)))], 1)


class Car:
    """One car: its sockets on the hangar Wi-Fi and, at most, one driver."""

    def __init__(self, gw, cid, cfg):
        self.gw, self.id, self.host = gw, cid, cfg["host"]
        self.ctl_port, self.vid_port = cfg.get("ctl_port", 80), cfg.get("vid_port", 81)
        self.pin = cfg.get("pin")
        self.ctl = self.vid = None
        self.pc = self.dc_ctl = self.dc_vid = None
        self.last_cmd = 0.0
        self.last_neutral = 0.0
        self.lights = False
        self.tel = {}
        self.rtt = []                  # driver internet-leg round trips, ms
        self.stats = {"cmd": 0, "blocked": 0, "frames": 0, "dropped": 0, "neutral": 0}
        self.tasks = []

    # ---- car side
    async def connect_car(self):
        self.ctl = await websockets.connect("ws://%s:%d/ctl" % (self.host, self.ctl_port), max_size=None, compression=None)
        self.vid = await websockets.connect("ws://%s:%d/video" % (self.host, self.vid_port), max_size=None, compression=None)
        for ws in (self.ctl, self.vid):          # Nagle off on our side too (the car sets it on its side, v0.7)
            sock = ws.transport.get_extra_info("socket")
            if sock is not None:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        fs, q = self.gw.video
        await self.ctl.send(bytes([0x03, FRAMESIZE[fs], q]))   # every car in the heat gets the same video
        self.tasks += [asyncio.ensure_future(self.car_ctl_rx()), asyncio.ensure_future(self.car_vid_rx())]

    async def car_ctl_rx(self):
        async for m in self.ctl:
            if isinstance(m, str):
                try:
                    self.tel = json.loads(m)
                except ValueError:
                    pass
                if '"rc"' in m:
                    continue                         # race-control replies stay with race control
            if self.dc_ctl and self.dc_ctl.readyState == "open":
                self.dc_ctl.send(m)

    async def car_vid_rx(self):
        async for m in self.vid:
            dc = self.dc_vid
            if not dc or dc.readyState != "open":
                continue
            if dc.bufferedAmount > VIDEO_MAX_BUFFERED:   # newest frame wins: never queue an old frame
                self.stats["dropped"] += 1
                continue
            dc.send(m)
            self.stats["frames"] += 1

    async def to_car(self, b):
        try:
            await self.ctl.send(b)
        except Exception:
            pass

    def neutral(self):
        return bytes([0x01, 0, 0, 0, 0, 1 if (self.lights or self.gw.red_flag) else 0])

    # ---- driver side
    async def attach(self, offer):
        if self.pc is not None:
            raise web.HTTPConflict(text="car %s already has a driver" % self.id)
        if self.ctl is None:
            await self.connect_car()
        pc = self.pc = RTCPeerConnection()
        self.last_cmd, self.first_cmd = now_ms() + SETUP_GRACE_MS, False   # ICE and DTLS get time to come up

        @pc.on("datachannel")
        def on_dc(dc):
            if dc.label == "ctl":
                self.dc_ctl = dc

                @dc.on("message")
                def on_msg(m):
                    self.from_driver(m)
            elif dc.label == "vid":
                self.dc_vid = dc

            @dc.on("close")
            def on_close():                          # the tab closed: SCTP says so long before ICE times out
                if self.pc is pc:
                    asyncio.ensure_future(self.detach())

        @pc.on("connectionstatechange")
        async def on_state():
            if pc.connectionState in ("failed", "closed", "disconnected"):
                await self.detach()

        await pc.setRemoteDescription(RTCSessionDescription(sdp=offer["sdp"], type=offer["type"]))
        await pc.setLocalDescription(await pc.createAnswer())
        return {"sdp": pc.localDescription.sdp, "type": pc.localDescription.type}

    def from_driver(self, m):
        if not isinstance(m, (bytes, bytearray)) or not m:
            self.stats["blocked"] += 1
            return
        t = m[0]
        if t == 0x01 and len(m) >= 6:
            self.last_cmd, self.first_cmd = now_ms(), True
            self.lights = bool(m[5] & 1)
            self.stats["cmd"] += 1
            if not self.gw.red_flag:
                asyncio.ensure_future(self.to_car(bytes(m[:6])))
        elif t == 0x02 and len(m) <= 16:
            asyncio.ensure_future(self.to_car(bytes(m)))           # echoed by the car: the driver sees the whole path
        elif t == 0x12 and len(m) == 9:
            self.rtt.append(now_ms() - struct.unpack("<d", m[1:9])[0])
            del self.rtt[:-40]
        else:
            self.stats["blocked"] += 1                             # 0x03 video settings, 0x04 race control, anything else

    async def detach(self):
        pc, self.pc, self.dc_ctl, self.dc_vid = self.pc, None, None, None
        if pc is not None:
            await pc.close()
        await self.to_car(self.neutral())

    async def tick(self):
        t = now_ms()
        if self.ctl is None:
            return
        if self.pc is not None and t - self.last_cmd > DRIVER_GONE_MS:
            await self.detach()
        stale = self.pc is None or not self.first_cmd or t - self.last_cmd > FAILSAFE_MS
        if (stale or self.gw.red_flag) and t - self.last_neutral >= NEUTRAL_EVERY_MS:
            self.last_neutral = t
            self.stats["neutral"] += 1
            await self.to_car(self.neutral())

    def gw_ping(self):
        if self.dc_ctl and self.dc_ctl.readyState == "open":
            self.dc_ctl.send(b"\x12" + struct.pack("<d", now_ms()))

    def status(self):
        return {"car": self.id, "driver": self.pc is not None, "car_link": self.ctl is not None,
                "internet_rtt_p50": pct(self.rtt, 50), "internet_rtt_p95": pct(self.rtt, 95),
                "fps": self.tel.get("fps"), "rssi": self.tel.get("rssi"), "bat": self.tel.get("bat"),
                "cls": self.tel.get("cls"), "failsafe": self.tel.get("fs"), **self.stats}


class Gateway:
    def __init__(self, cfg):
        self.secret = cfg["secret"]
        self.admin = cfg["admin_token"]
        self.video = (cfg.get("video", {}).get("size", "QVGA"), int(cfg.get("video", {}).get("quality", 14)))
        self.cars = {cid: Car(self, cid, c) for cid, c in cfg["cars"].items()}
        self.red_flag = False
        self.page = driving_page()

    async def loop(self):
        k = 0
        while True:
            await asyncio.sleep(0.005)
            for c in self.cars.values():
                await c.tick()
            k += 1
            if k % (GW_PING_MS // 5) == 0:
                for c in self.cars.values():
                    c.gw_ping()

    # ---- driver API (public)
    async def h_drive(self, req):
        return web.Response(text=self.page, content_type="text/html", headers={"Cache-Control": "no-store"})

    async def h_offer(self, req):
        o = await req.json()
        car = self.cars.get(str(o.get("car", "")))
        if car is None or not check_token(self.secret, car.id, str(o.get("token", ""))):
            raise web.HTTPForbidden(text="no valid slot for this car")
        try:
            return web.json_response(await car.attach(o))
        except OSError as e:
            raise web.HTTPServiceUnavailable(text="car %s not reachable on the hangar Wi-Fi: %s" % (car.id, e))

    # ---- race control API (127.0.0.1 only, admin token)
    def _admin(self, req):
        if req.headers.get("X-Admin") != self.admin:
            raise web.HTTPForbidden()

    async def h_status(self, req):
        self._admin(req)
        return web.json_response({"red_flag": self.red_flag, "video": self.video, "cars": [c.status() for c in self.cars.values()]})

    async def h_flag(self, req):
        self._admin(req)
        self.red_flag = (await req.json()).get("red", True)
        for c in self.cars.values():
            await c.to_car(c.neutral())
        return web.json_response({"red_flag": self.red_flag})

    async def h_class(self, req):
        self._admin(req)
        o = await req.json()
        car = self.cars[str(o["car"])]
        pin = int(car.pin)
        await car.to_car(bytes([0x04, pin & 255, pin >> 8, 1, int(o["cls"]), 0]))
        return web.json_response({"sent": True})

    async def h_token(self, req):
        self._admin(req)
        o = await req.json()
        return web.json_response({"token": make_token(self.secret, str(o["car"]), int(o.get("minutes", 10)))})


async def main(cfg_path):
    cfg = json.load(open(cfg_path))
    gw = Gateway(cfg)
    pub = web.Application()
    pub.add_routes([web.get("/drive", gw.h_drive), web.post("/offer", gw.h_offer)])
    rc = web.Application()
    rc.add_routes([web.get("/rc/status", gw.h_status), web.post("/rc/flag", gw.h_flag),
                   web.post("/rc/class", gw.h_class), web.post("/rc/token", gw.h_token)])
    for app, host, port in ((pub, cfg.get("bind", "0.0.0.0"), cfg.get("port", 8443)), (rc, "127.0.0.1", cfg.get("rc_port", 8444))):
        r = web.AppRunner(app)
        await r.setup()
        await web.TCPSite(r, host, port).start()
    print("gateway: drivers on :%d, race control on 127.0.0.1:%d, cars %s" % (cfg.get("port", 8443), cfg.get("rc_port", 8444), list(gw.cars)), flush=True)
    await gw.loop()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "config.example.json")))
