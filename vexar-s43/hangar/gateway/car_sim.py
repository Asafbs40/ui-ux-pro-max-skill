"""A stand-in VEXAR S-43 for testing the hangar gateway without hardware.

Speaks the v0.7 firmware protocol: /ctl (0x01 drive, 0x02 ping echo, 0x03 video settings, 0x04 race
control, JSON telemetry once a second) and /video (one JPEG per message, FPS frames a second). Each JPEG
carries its send time (wall clock, ms) in a COM segment so a test can measure frame transit; a browser
decodes it like any JPEG. The sim also applies the car's own failsafe (250 ms) and logs what it obeyed.

UDP mode (firmware v0.8): one port, HELLO with the car's key, drive packets dropped when their seq is not
newer than the last one applied, each JPEG sent as numbered fragments of 1400 bytes. --loss drops that share
of video fragments and control datagrams at random, to show what a lossy Wi-Fi does to the link.

Timing (firmware v0.12): --lap 1.5 makes the car pass the light line every 1.5 s (with a repeat after 0.1 s now and then, as
when a car turns round on the line). Its clock starts at a random value and runs 20 ppm fast. --truth FILE gets the real times.

Run:  python car_sim.py [ctl_port 8101] [vid_port 8102] [fps 30]
      python car_sim.py --udp 4210 [--fps 30] [--loss 0.05] [--stream 1]   (--stream 1: v0.9 fragment counts)
"""
import asyncio
import random
import io
import json
import struct
import sys
import time

import websockets
from PIL import Image, ImageDraw

FAILSAFE_MS = 250


def frames(n=8, size=(320, 240)):
    """A few QVGA test frames (a road and a moving bar), ~8-10 kB each like the real camera at q14."""
    out = []
    for k in range(n):
        im = Image.new("RGB", size, (40, 44, 52))
        d = ImageDraw.Draw(im)
        d.polygon([(0, 240), (320, 240), (200, 120), (120, 120)], fill=(70, 72, 78))
        x = 20 + k * 35
        d.rectangle([x, 60, x + 30, 100], fill=(228, 255, 0))
        for i in range(0, 320, 8):                     # texture so the JPEG size is realistic
            d.line([(i, 0), (i + 40, 120)], fill=(30 + i % 50, 60, 90))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=70)
        out.append(b.getvalue())
    return out


def stamp(jpeg, ms):
    p = b"VXT" + struct.pack("<d", ms)
    return jpeg[:2] + b"\xff\xfe" + struct.pack(">H", len(p) + 2) + p + jpeg[2:]


class Sim:
    def __init__(self, fps):
        self.fps = fps
        self.last_cmd = 0.0
        self.steer = self.thr = 0
        self.failsafe = True
        self.log = []                                  # (t_ms, steer, thr) obeyed
        self.cls, self.video = "ROOKIE", None
        self.frames = frames()

    def obey(self, m):
        self.steer, self.thr = struct.unpack("bb", m[3:5])
        self.last_cmd = time.monotonic() * 1000
        self.failsafe = False
        self.log.append((self.last_cmd, self.steer, self.thr))
        del self.log[:-2000]

    def telemetry(self, **kw):
        return {"fps": self.fps, "rssi": -48, "bat": 4.05, "cls": self.cls, "cap": 750, "st": 100,
                "fs": int(self.failsafe), "tc": 52, "age": 18, "agx": 31, **kw}

    async def ctl(self, ws):
        async def telemetry():
            while True:
                await asyncio.sleep(1.0)
                await ws.send(json.dumps(self.telemetry()))
        t = asyncio.ensure_future(telemetry())
        try:
            async for m in ws:
                if not isinstance(m, bytes) or not m:
                    continue
                if m[0] == 0x01 and len(m) >= 6:
                    self.obey(m)
                elif m[0] == 0x02:
                    await ws.send(m)
                elif m[0] == 0x03 and len(m) >= 3:
                    self.video = (m[1], m[2])
                elif m[0] == 0x04 and len(m) >= 6:
                    if m[3] == 1:
                        self.cls = ["ROOKIE", "PRO", "RACE", "OPEN"][min(m[4], 3)]
                    await ws.send(json.dumps({"rc": "ok", "cls": self.cls, "cal": 420}))
        finally:
            t.cancel()
            self.failsafe = True                       # socket closed -> failsafe, as the firmware does

    async def vid(self, ws):
        k = 0
        while True:
            await ws.send(stamp(self.frames[k % len(self.frames)], time.time() * 1000))
            k += 1
            await asyncio.sleep(1.0 / self.fps)

    async def watchdog(self):
        while True:
            await asyncio.sleep(0.01)
            if not self.failsafe and time.monotonic() * 1000 - self.last_cmd > FAILSAFE_MS:
                self.failsafe = True
                self.steer = self.thr = 0


KEY = 0x56583433
CHUNK = 1400


class UdpSim(asyncio.DatagramProtocol):
    """Firmware v0.8 hangar link (vexar_car.ino: udpTask, sendFrameUdp, sendTelemetry)."""

    def __init__(self, sim, loss, stream=False):
        self.stream = stream
        self.sim, self.loss, self.peer, self.seen, self.last_seq, self.fid = sim, loss, None, 0, None, 0
        self.stale = 0
        self.cross, self.n_cross, self.boot = {}, 0, random.randrange(65536)
        self.t_boot, self.ppm = time.monotonic() - random.uniform(5, 500), 20e-6

    def clock_us(self, t=None):
        return int(((time.monotonic() if t is None else t) - self.t_boot) * (1 + self.ppm) * 1e6)

    async def timing(self, lap, truth):
        """Crossings at known times; repeated every 40 ms until the gateway confirms, like timingSend()."""
        nxt = time.monotonic() + lap
        while True:
            await asyncio.sleep(0.04)
            now = time.monotonic()
            if now >= nxt and self.live():
                for t in [nxt] + ([nxt + 0.03] if self.n_cross % 3 == 0 else []):
                    self.n_cross += 1
                    self.cross[self.n_cross] = (self.clock_us(t - 0.004), 8000)      # 8 ms in the light
                if truth:
                    with open(truth, "a") as f:
                        f.write("%.6f\n" % nxt)
                nxt += lap + random.uniform(-0.1, 0.1)
            elif now >= nxt:
                nxt = now + lap
            for cid, (t0, w) in list(self.cross.items())[:1]:        # the oldest only, as the car does
                self.send(b"\x20" + struct.pack("<HHqI", cid, self.boot, t0, w))

    def connection_made(self, tr):
        self.tr = tr

    def lost(self):
        return self.loss and random.random() < self.loss

    def send(self, b):
        if self.peer and not self.lost():
            self.tr.sendto(b, self.peer)

    def datagram_received(self, d, addr):
        if self.lost() or not d:
            return
        if d[0] == 0x10:
            if len(d) >= 5 and struct.unpack("<I", d[1:5])[0] == KEY:
                if addr != self.peer:
                    self.peer, self.last_seq = addr, None
                elif time.monotonic() * 1000 - self.sim.last_cmd > FAILSAFE_MS:
                    self.last_seq = None
                self.seen = time.monotonic()
                self.send(json.dumps({"hello": "001", "fw": "0.9" if self.stream else "0.8"}).encode())
            return
        if addr != self.peer:
            return
        self.seen = time.monotonic()
        if d[0] == 0x01 and len(d) >= 6:
            seq = d[1] | d[2] << 8
            if self.last_seq is not None and ((seq - self.last_seq) & 0xFFFF) >= 0x8000 or seq == self.last_seq:
                self.stale += 1
                return
            self.last_seq = seq
            self.sim.obey(d)
        elif d[0] == 0x02:
            self.send(d)
        elif d[0] == 0x03 and len(d) >= 3:
            self.sim.video = (d[1], d[2])
        elif d[0] == 0x20 and len(d) == 5:
            cid, boot = struct.unpack("<HH", d[1:])
            if boot == self.boot:
                self.cross.pop(cid, None)
        elif d[0] == 0x21 and len(d) == 9:
            self.send(d + struct.pack("<q", self.clock_us()))
        elif d[0] == 0x04 and len(d) >= 6:
            if d[3] == 1:
                self.sim.cls = ["ROOKIE", "PRO", "RACE", "OPEN"][min(d[4], 3)]
            self.send(json.dumps({"rc": "ok", "cls": self.sim.cls, "cal": 420}).encode())

    def live(self):
        return self.peer and time.monotonic() - self.seen < 2.0

    async def video(self):
        k = 0
        while True:
            await asyncio.sleep(1.0 / self.sim.fps)
            if not self.live():
                continue
            jpg = stamp(self.sim.frames[k % len(self.sim.frames)], time.time() * 1000)
            k += 1
            self.fid = (self.fid + 1) & 0xFFFF
            n = (len(jpg) + CHUNK - 1) // CHUNK
            for i in range(n):
                cnt = n if (i == n - 1 or not self.stream) else 0   # v0.9 streaming: count only on the last fragment
                self.send(bytes([0x30, self.fid & 255, self.fid >> 8, i, cnt, 3, 0, 0]) + jpg[i * CHUNK:(i + 1) * CHUNK])

    async def telemetry(self):
        while True:
            await asyncio.sleep(0.5)
            if self.live():
                self.send(json.dumps(self.sim.telemetry(udp=1, stale=self.stale)).encode())


async def main_udp(port, fps, loss, stream=False, lap=0, truth=None):
    s = Sim(fps)
    u = UdpSim(s, loss, stream)
    await asyncio.get_running_loop().create_datagram_endpoint(lambda: u, local_addr=("127.0.0.1", port))
    print("car_sim v0.8: UDP :%d  %d fps  loss %.0f %%" % (port, fps, 100 * loss), flush=True)
    await asyncio.gather(s.watchdog(), u.video(), u.telemetry(), *([u.timing(lap, truth)] if lap else []))


async def main(ctl_port=8101, vid_port=8102, fps=30):
    s = Sim(fps)
    async with websockets.serve(s.ctl, "127.0.0.1", ctl_port, compression=None), \
            websockets.serve(s.vid, "127.0.0.1", vid_port, compression=None):
        print("car_sim: /ctl :%d  /video :%d  %d fps" % (ctl_port, vid_port, fps), flush=True)
        await s.watchdog()


if __name__ == "__main__":
    av = sys.argv[1:]
    if av and av[0] == "--udp":
        opt = dict(zip(av[2::2], av[3::2]))
        asyncio.run(main_udp(int(av[1]), int(opt.get("--fps", 30)), float(opt.get("--loss", 0)), opt.get("--stream") == "1",
                             float(opt.get("--lap", 0)), opt.get("--truth")))
    else:
        asyncio.run(main(*[int(x) for x in av]))
