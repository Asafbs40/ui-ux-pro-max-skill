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

Car link (per car in the config, "transport"):
  * "udp" (firmware v0.8+, the hangar default): control, telemetry and video as UDP datagrams on the car's
    port 4210. Video comes as numbered fragments; a frame missing one is dropped when a newer frame starts,
    and nothing is ever resent. The gateway says HELLO with the car's key every 500 ms (the car obeys only
    that peer). Drive packets are also re-ordered by seq here: the driver's channel is unordered.
  * "ws": the car's /ctl and :81/video WebSockets (firmware v0.7, or any car in its own-AP mode).

Lap timing (firmware v0.12, TIMING.md): each car reports the moment it passed the light line, in its own clock (0x20,
repeated until confirmed). timing.py puts all cars on this machine's clock and turns crossings into laps.
GET /rc/laps, POST /rc/session start a new count; laps are also appended to the file in "timing.log".

Broadcast (../../broadcast/director): with "broadcast" in the config a read-only WebSocket /tv on its own port gives the
broadcast computer the cars' pictures and every crossing. It can send nothing to a car or a driver, a driver's frame always
leaves first, and a slow broadcast computer loses frames instead of making anyone wait.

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
from aiortc.rtcsctptransport import RTCSctpTransport
import websockets

from timing import CarClock, LapCounter, close_calls

HERE = os.path.dirname(os.path.abspath(__file__))
WEB_H = os.path.join(HERE, "..", "..", "firmware", "vexar_car", "web.h")
FAILSAFE_MS = 150             # gateway failsafe; the car's own is 250
NEUTRAL_EVERY_MS = 20         # while in failsafe or red flag, a neutral command this often (the car's heartbeat)
VIDEO_MAX_BUFFERED = 0        # bytes allowed waiting in the video channel before a new frame is dropped
GW_PING_MS = 500              # internet-leg ping to each driver
CLOCK_PING_MS = 250           # how often each car's clock is read
SCTP_WINDOW = 24 * 1024       # bytes that may be on their way to a driver unacknowledged (0 = aiortc's own rule), see below
SETUP_GRACE_MS = 8000         # a new driver has this long to open the channels before the car is freed
DRIVER_GONE_MS = 2000         # no command at all for this long (the page sends one every 20 ms): free the car
FRAMESIZE = {"QVGA": 5, "HVGA": 7, "VGA": 8}   # esp32-camera framesize_t values the firmware accepts


# A frame is ~9 KB = 8 SCTP chunks. aiortc sends at most 4 chunks and then waits for the browser's ACK before it sends
# the rest, so every frame took at least one extra internet round trip (two or three after a lost packet, which shrinks
# the window). The window below lets a whole frame leave at once. It cannot flood the link: a new frame is sent only
# when the previous one has left the buffer (VIDEO_MAX_BUFFERED), and never more than SCTP_WINDOW is under way.
# Measured: test_internet.py.
_transmit_aiortc = RTCSctpTransport._transmit


async def _transmit_whole_frame(self):
    if SCTP_WINDOW:
        self._cwnd = max(self._cwnd, SCTP_WINDOW)
    while True:
        left = len(self._outbound_queue)
        await _transmit_aiortc(self)
        if not SCTP_WINDOW or not self._outbound_queue or len(self._outbound_queue) >= left or self._flight_size >= self._cwnd:
            return


RTCSctpTransport._transmit = _transmit_whole_frame
PIECE = 1100                  # bytes of a frame per message: one SCTP chunk, one packet


def split_frame(fid, jpg):
    """One JPEG as messages of PIECE bytes plus one parity message (the XOR of the others), so a frame that loses any
    single packet on the internet is rebuilt by shim.js at once instead of being thrown away (nothing is resent).
    Header: 0x31, frame id lo, hi, index (== count: the parity), count, JPEG length lo, hi, 0."""
    n = (len(jpg) + PIECE - 1) // PIECE
    if n > 254 or len(jpg) > 65535:                  # larger than any frame the league uses: as one message
        return [jpg]
    head = lambda i: bytes([0x31, fid & 255, fid >> 8 & 255, i, n, len(jpg) & 255, len(jpg) >> 8, 0])
    parts = [jpg[i * PIECE:(i + 1) * PIECE] for i in range(n)]
    x = 0
    for p in parts:
        x ^= int.from_bytes(p.ljust(PIECE, b"\0"), "little")
    return [head(i) + p for i, p in enumerate(parts)] + [head(n) + x.to_bytes(PIECE, "little")]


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


class UdpLink(asyncio.DatagramProtocol):
    """Firmware v0.8 hangar link: one UDP socket per car (see vexar_car.ino, udpTask / sendFrameUdp)."""

    def __init__(self, car):
        self.car, self.tr = car, None
        self.fid, self.parts, self.n = None, {}, 0
        self.incomplete = 0

    def connection_made(self, tr):
        self.tr = tr

    def send(self, b):
        if self.tr is not None:
            self.tr.sendto(b)

    def datagram_received(self, d, addr):
        if not d:
            return
        if d[0] == 0x30 and len(d) > 8:            # video fragment
            # count n is 0 on the fragments of a frame the car streams during readout (v0.9); its last
            # fragment carries the real count. v0.8 sends the count on every fragment. Both end the same way.
            fid, i, n = d[1] | d[2] << 8, d[3], d[4]
            if fid != self.fid:                     # a newer frame started: the unfinished one is gone
                if self.fid is not None and self.parts:
                    self.incomplete += 1
                self.fid, self.parts, self.n = fid, {}, 0
            self.parts[i] = d[8:]
            if n:
                self.n = n
            if self.n and len(self.parts) == self.n:
                frame = b"".join(self.parts[k] for k in range(self.n))
                self.parts, self.n = {}, 0
                self.car.from_car_video(frame)
        elif d[0] == 0x20 and len(d) == 17:
            bid, boot, t0, width = struct.unpack("<HHqI", d[1:])
            self.send(d[:5])                          # confirm first: the car stops repeating it
            self.car.crossing(boot, bid, t0, width)
        elif d[0] == 0x21 and len(d) == 17:
            sent, car_us = struct.unpack("<dq", d[1:])
            self.car.clock.sample(sent, time.monotonic(), car_us / 1e6)
        elif d[:1] == b"{":
            self.car.from_car_ctl(d.decode("utf-8", "replace"))
        else:
            self.car.from_car_ctl(bytes(d))      # 0x02 ping echo


class Car:
    """One car: its sockets on the hangar Wi-Fi and, at most, one driver."""

    def __init__(self, gw, cid, cfg):
        self.gw, self.id, self.host = gw, cid, cfg["host"]
        self.ctl_port, self.vid_port = cfg.get("ctl_port", 80), cfg.get("vid_port", 81)
        self.transport = cfg.get("transport", "udp")
        self.udp_port, self.key = cfg.get("udp_port", 4210), int(cfg.get("key", 0x56583433))
        self.udp = None
        self.last_seq = None          # last driver seq accepted (the driver's channel is unordered)
        self.out_seq = 0              # the gateway numbers every drive packet it sends: it is the car's only sender,
                                      # so its own neutral packets are never "older" than the driver's (v0.8 drops those)
        self.pin = cfg.get("pin")
        self.ctl = self.vid = None
        self.pc = self.dc_ctl = self.dc_vid = None
        self.vid_fid = 0
        self.last_cmd = 0.0
        self.last_neutral = 0.0
        self.lights = False
        self.tel = {}
        self.rtt = []                  # driver internet-leg round trips, ms
        self.stats = {"cmd": 0, "blocked": 0, "frames": 0, "dropped": 0, "neutral": 0}
        self.tasks = []
        self.clock = CarClock()
        self.laps = LapCounter(cid, gw.min_lap_s)
        self.throttle = 0             # last throttle sent to the car: a crossing in reverse is not a lap

    def crossing(self, boot, cid, t0, width):
        was = self.laps.last
        lap = self.laps.crossing(self.clock, boot, cid, t0, width, self.throttle < 0)
        if self.laps.last != was and self.laps.last and self.clock.ready():
            self.gw.tv_event({"k": "cross", "car": self.id, "t": round(self.clock.to_gateway(self.laps.last[1]), 4)})
        if lap:
            self.gw.lap(lap)

    # ---- car side
    async def connect_car(self):
        if self.transport == "udp":
            loop = asyncio.get_running_loop()
            _, self.udp = await loop.create_datagram_endpoint(lambda: UdpLink(self), remote_addr=(self.host, self.udp_port))
            self.ctl = self.udp                     # "car link is up" for the rest of the code
            self.hello()
            self.udp.send(self.gw.video_packet())
            return
        self.ctl = await websockets.connect("ws://%s:%d/ctl" % (self.host, self.ctl_port), max_size=None, compression=None)
        self.vid = await websockets.connect("ws://%s:%d/video" % (self.host, self.vid_port), max_size=None, compression=None)
        for ws in (self.ctl, self.vid):          # Nagle off on our side too (the car sets it on its side, v0.7)
            sock = ws.transport.get_extra_info("socket")
            if sock is not None:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        await self.ctl.send(self.gw.video_packet())   # every car in the heat gets the same video
        self.tasks += [asyncio.ensure_future(self.car_ctl_rx()), asyncio.ensure_future(self.car_vid_rx())]

    def hello(self):
        self.udp.send(b"\x10" + struct.pack("<I", self.key))

    def from_car_ctl(self, m):
        if isinstance(m, str):
            try:
                t = json.loads(m)
            except ValueError:
                return
            if "hello" in t:
                self.tel["fw"] = t.get("fw")
                return
            if "rc" in t:
                self.tel["cls"] = t.get("cls", self.tel.get("cls"))
                return                               # race-control replies stay with race control
            self.tel.update(t)
        if self.dc_ctl and self.dc_ctl.readyState == "open":
            self.dc_ctl.send(m)

    def from_car_video(self, m):
        self.to_driver(m)                            # the driver first, always
        if self.gw.tv:
            self.gw.tv_frame(self.id, m)

    def to_driver(self, m):
        dc = self.dc_vid
        if not dc or dc.readyState != "open":
            return
        if dc.bufferedAmount > VIDEO_MAX_BUFFERED:   # newest frame wins: never queue an old frame
            self.stats["dropped"] += 1
            return
        self.vid_fid = (self.vid_fid + 1) & 0xFFFF
        for part in (split_frame(self.vid_fid, m) if self.gw.fec else [m]):
            dc.send(part)
        self.stats["frames"] += 1

    async def car_ctl_rx(self):
        async for m in self.ctl:
            self.from_car_ctl(m)

    async def car_vid_rx(self):
        async for m in self.vid:
            self.from_car_video(m)

    async def to_car(self, b):
        if b[:1] == b"\x01":
            self.out_seq = (self.out_seq + 1) & 0xFFFF
            b = bytes([1, self.out_seq & 255, self.out_seq >> 8]) + bytes(b[3:6])
            thr = struct.unpack("b", b[4:5])[0]
            if thr:                                  # rolling on after a lift still counts as the last direction
                self.throttle = thr
        try:
            if self.udp is not None:
                self.udp.send(b)
            else:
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
        self.last_seq = None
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
            seq = m[1] | m[2] << 8
            if self.last_seq is not None and ((seq - self.last_seq) & 0xFFFF) >= 0x8000:
                self.stats["stale"] = self.stats.get("stale", 0) + 1   # overtaken on the unordered channel
                return
            self.last_seq = seq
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
        if self.udp is not None:
            self.hello()                             # keeps the car's peer alive (its PEER_TIMEOUT_MS is 2 s)
        if self.dc_ctl and self.dc_ctl.readyState == "open":
            self.dc_ctl.send(b"\x12" + struct.pack("<d", now_ms()))

    def status(self):
        return {"car": self.id, "transport": self.transport, "fw": self.tel.get("fw"),
                "incomplete_frames": self.udp.incomplete if self.udp else None, "driver": self.pc is not None, "car_link": self.ctl is not None,
                "internet_rtt_p50": pct(self.rtt, 50), "internet_rtt_p95": pct(self.rtt, 95),
                "fps": self.tel.get("fps"), "rssi": self.tel.get("rssi"), "bat": self.tel.get("bat"),
                "cls": self.tel.get("cls"), "failsafe": self.tel.get("fs"), "crossings": self.tel.get("tim"),
                "laps": len(self.laps.laps), "clock_error_ms": self.clock.error_ms(), **self.stats}


class TvClient:
    def __init__(self):
        self.events, self.frames, self.wake = [], {}, asyncio.Event()


class Gateway:
    def __init__(self, cfg):
        self.secret = cfg["secret"]
        self.admin = cfg["admin_token"]
        self.video = (cfg.get("video", {}).get("size", "QVGA"), int(cfg.get("video", {}).get("quality", 14)))
        v = cfg.get("video", {})
        # v0.9 firmware: camera speed level 0-2 (255 = each car keeps the level its own boot test chose) and
        # streaming during readout. One value for the whole heat, so every car runs the same camera (AEQUITAS).
        self.cam_level, self.cam_stream = int(v.get("level", 255)), int(bool(v.get("stream", True)))
        self.exposure = max(0, min(40, int(v.get("exposure_ms", 0))))   # v0.10: 0 = automatic, else a fixed exposure for every car
        self.fec = bool(v.get("parity", True))
        t = cfg.get("timing", {})
        self.min_lap_s, self.lap_log = float(t.get("min_lap_s", 20)), t.get("log")
        self.lap_list = []
        self.cars = {cid: Car(self, cid, c) for cid, c in cfg["cars"].items()}
        self.red_flag = False
        self.yellow = None                           # car number the yellow flag is for; information only, never touches a car
        self.session_t = None
        self.tv = set()                              # broadcast computers listening
        self.page = driving_page()

    # ---- broadcast: read only
    def tv_event(self, o):
        m = json.dumps(o)
        for c in list(self.tv):
            c.events.append(m)
            c.wake.set()

    def tv_frame(self, cid, jpg):
        t = time.monotonic()
        for c in self.tv:
            c.frames[cid] = (t, jpg)                 # newest wins: an unsent older frame is replaced
            c.wake.set()

    def tv_state(self):
        return {"k": "state", "t": round(time.monotonic(), 4), "session": self.session_t, "red": self.red_flag, "yellow": self.yellow,
                "cars": {c.id: {"fps": c.tel.get("fps"), "rssi": c.tel.get("rssi"), "bat": c.tel.get("bat"), "driver": c.pc is not None} for c in self.cars.values()}}

    async def h_tv(self, req):
        if not hmac.compare_digest(req.query.get("token", ""), self.tv_token):
            raise web.HTTPForbidden()
        ws = web.WebSocketResponse(heartbeat=5, compress=False)
        await ws.prepare(req)
        c = TvClient()
        self.tv.add(c)

        async def send():
            last = 0.0
            while not ws.closed:
                try:
                    await asyncio.wait_for(c.wake.wait(), 0.1)
                except asyncio.TimeoutError:
                    pass
                c.wake.clear()
                while c.events:
                    await ws.send_str(c.events.pop(0))
                if time.monotonic() - last > 0.1:
                    last = time.monotonic()
                    await ws.send_str(json.dumps(self.tv_state()))
                for cid in list(c.frames):
                    t, jpg = c.frames.pop(cid)
                    k = cid.encode()
                    await ws.send_bytes(bytes([len(k)]) + k + struct.pack("<d", t) + jpg)
        task = asyncio.ensure_future(send())
        try:
            async for _ in ws:                       # whatever it sends is ignored: this side is read only
                pass
        finally:
            self.tv.discard(c)
            task.cancel()
        return ws

    def lap(self, lap):
        self.lap_list.append(lap)
        if self.lap_log:
            with open(self.lap_log, "a", encoding="utf-8") as f:
                f.write(json.dumps(lap) + "\n")

    def video_packet(self):
        fs, q = self.video
        return bytes([0x03, FRAMESIZE[fs], q, self.cam_level & 255, self.cam_stream, self.exposure])

    async def loop(self):
        k = 0
        while True:
            await asyncio.sleep(0.005)
            for c in self.cars.values():
                await c.tick()
            k += 1
            if k % (CLOCK_PING_MS // 5) == 0:
                for c in self.cars.values():
                    if c.udp is not None:
                        c.udp.send(b"\x21" + struct.pack("<d", time.monotonic()))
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
        o = await req.json()
        if "yellow" in o:                            # a car number, or null when the track is clear. The cars are not touched
            self.yellow = str(o["yellow"]) if o["yellow"] is not None else None
            return web.json_response({"red_flag": self.red_flag, "yellow": self.yellow})
        self.red_flag = o.get("red", True)
        for c in self.cars.values():
            await c.to_car(c.neutral())
        return web.json_response({"red_flag": self.red_flag})

    async def h_laps(self, req):
        self._admin(req)
        return web.json_response({"laps": self.lap_list, "close_calls": close_calls(self.lap_list),
                                  "ignored": {c.id: c.laps.ignored for c in self.cars.values()}})

    async def h_session(self, req):
        self._admin(req)
        self.lap_list = []
        for c in self.cars.values():
            c.laps.reset()
        self.session_t, self.yellow = round(time.monotonic(), 4), None
        self.tv_event({"k": "session", "t": self.session_t})
        return web.json_response({"ok": True})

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
                   web.post("/rc/class", gw.h_class), web.post("/rc/token", gw.h_token),
                   web.get("/rc/laps", gw.h_laps), web.post("/rc/session", gw.h_session)])
    apps = [(pub, cfg.get("bind", "0.0.0.0"), cfg.get("port", 8443)), (rc, "127.0.0.1", cfg.get("rc_port", 8444))]
    tv = cfg.get("broadcast")
    if tv:
        gw.tv_token = tv["token"]
        a = web.Application()
        a.add_routes([web.get("/tv", gw.h_tv)])
        apps.append((a, tv.get("bind", "127.0.0.1"), tv.get("port", 8445)))
    for app, host, port in apps:
        r = web.AppRunner(app)
        await r.setup()
        await web.TCPSite(r, host, port).start()
    for c in gw.cars.values():                   # UDP cars: say HELLO now, so telemetry flows before any driver
        if c.transport == "udp":
            try:
                await c.connect_car()
            except OSError as e:
                print("car %s: %s" % (c.id, e), flush=True)
    print("gateway: drivers on :%d, race control on 127.0.0.1:%d, cars %s" % (cfg.get("port", 8443), cfg.get("rc_port", 8444), list(gw.cars)), flush=True)
    await gw.loop()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "config.example.json")))
