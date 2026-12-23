"""A stand-in VEXAR S-43 for testing the hangar gateway without hardware.

Speaks the v0.7 firmware protocol: /ctl (0x01 drive, 0x02 ping echo, 0x03 video settings, 0x04 race
control, JSON telemetry once a second) and /video (one JPEG per message, FPS frames a second). Each JPEG
carries its send time (wall clock, ms) in a COM segment so a test can measure frame transit; a browser
decodes it like any JPEG. The sim also applies the car's own failsafe (250 ms) and logs what it obeyed.

Run:  python car_sim.py [ctl_port 8101] [vid_port 8102] [fps 30]
"""
import asyncio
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

    async def ctl(self, ws):
        async def telemetry():
            while True:
                await asyncio.sleep(1.0)
                await ws.send(json.dumps({"fps": self.fps, "rssi": -48, "bat": 4.05, "cls": self.cls, "cap": 750,
                                          "st": 100, "fs": int(self.failsafe), "tc": 52, "age": 18, "agx": 31}))
        t = asyncio.ensure_future(telemetry())
        try:
            async for m in ws:
                if not isinstance(m, bytes) or not m:
                    continue
                if m[0] == 0x01 and len(m) >= 6:
                    self.steer, self.thr = struct.unpack("bb", m[3:5])
                    self.last_cmd = time.monotonic() * 1000
                    self.failsafe = False
                    self.log.append((self.last_cmd, self.steer, self.thr))
                    del self.log[:-2000]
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


async def main(ctl_port=8101, vid_port=8102, fps=30):
    s = Sim(fps)
    async with websockets.serve(s.ctl, "127.0.0.1", ctl_port, compression=None), \
            websockets.serve(s.vid, "127.0.0.1", vid_port, compression=None):
        print("car_sim: /ctl :%d  /video :%d  %d fps" % (ctl_port, vid_port, fps), flush=True)
        await s.watchdog()


if __name__ == "__main__":
    a = [int(x) for x in sys.argv[1:]]
    asyncio.run(main(*a))
