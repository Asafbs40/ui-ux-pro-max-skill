"""What the driver's internet connection does to a video frame: simulated round trip and loss between gateway and driver.

One simulated car (car_sim.py, UDP), the real gateway code and a WebRTC client in one process. Every datagram between
gateway and driver is delayed by half the round trip and dropped at random. Reported: frame time from the car to the
driver MINUS the one-way delay, i.e. only what the system adds on top of the distance.

Run:  python test_internet.py            all cases, in parallel (~15 s), writes test_internet_results.json
"""
import asyncio, json, os, random, subprocess, struct, sys, time
import aioice.ice
from aiortc import RTCPeerConnection, RTCSessionDescription
import gateway
from assemble import Assembler

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = [(10, 0), (20, 0), (20, .01), (60, 0), (60, .01), (60, .03)]     # round trip ms, loss share
SECONDS = 9


def pct(v, p):
    s = sorted(v)
    return round(s[min(len(s) - 1, int(p / 100 * len(s)))], 1) if s else None


async def one(port, window, rtt, loss):
    gateway.SCTP_WINDOW = window
    send0 = aioice.ice.Connection.sendto
    net = {"on": False}

    async def sendto(self, data, component):
        if net["on"] and random.random() < loss:
            return
        asyncio.get_running_loop().call_later(rtt / 2000, lambda: asyncio.ensure_future(quiet(send0(self, data, component))))

    async def quiet(c):
        try:
            await c
        except ConnectionError:
            pass
    aioice.ice.Connection.sendto = sendto
    sim = subprocess.Popen([sys.executable, os.path.join(HERE, "car_sim.py"), "--udp", str(port), "--stream", "1"], stdout=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
        gw = gateway.Gateway({"secret": "x", "admin_token": "x", "video": {"parity": window > 0}, "cars": {"001": {"host": "127.0.0.1", "udp_port": port}}})
        loop = asyncio.ensure_future(gw.loop())
        pc = RTCPeerConnection()
        ctl, vid = (pc.createDataChannel(n, ordered=False, maxRetransmits=0) for n in ("ctl", "vid"))
        await pc.setLocalDescription(await pc.createOffer())
        await pc.setRemoteDescription(RTCSessionDescription(**await gw.cars["001"].attach({"sdp": pc.localDescription.sdp, "type": pc.localDescription.type})))
        while vid.readyState != "open" or ctl.readyState != "open":
            await asyncio.sleep(.02)
        got = []

        def on_frame(m):
            assert m[:2] == b"\xff\xd8" and m[-2:] == b"\xff\xd9"          # whole, also when it was rebuilt
            i = m.find(b"VXT")
            now = time.time() * 1000
            got.append((now, now - struct.unpack("<d", m[i + 3:i + 11])[0] - rtt / 2))
        asm = Assembler(on_frame)
        vid.on("message", asm)
        net["on"] = True
        t0, seq = time.time(), 0
        while time.time() - t0 < SECONDS:
            seq += 1
            ctl.send(bytes([1, seq & 255, seq >> 8, 0, 0, 0]))
            await asyncio.sleep(.02)
        got = [g for g in got if g[0] > t0 * 1000 + 1000]
        gaps = [b[0] - a[0] for a, b in zip(got, got[1:])]
        print(json.dumps({"rtt": rtt, "loss": loss, "window": window, "added_p50": pct([g[1] for g in got], 50), "added_p95": pct([g[1] for g in got], 95),
                          "fps": round(len(got) / (SECONDS - 1), 1), "gap_p95": pct(gaps, 95), "gap_max": pct(gaps, 100), "rebuilt": asm.rebuilt}), flush=True)
        loop.cancel()
    finally:
        sim.terminate()
    os._exit(0)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        asyncio.run(one(int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])))
    new, out = gateway.SCTP_WINDOW, []
    for w in (0, new):                                        # six at a time, so the cases do not compete for the CPU
        ps = [subprocess.Popen([sys.executable, __file__, str(4300 + i + (20 if w else 0)), str(w), str(r), str(l)], stdout=subprocess.PIPE, text=True) for i, (r, l) in enumerate(CASES)]
        out += [json.loads(p.communicate(timeout=60)[0].splitlines()[-1]) for p in ps]
    for o in out:
        print(o)
    json.dump(out, open(os.path.join(HERE, "test_internet_results.json"), "w"), indent=1)
