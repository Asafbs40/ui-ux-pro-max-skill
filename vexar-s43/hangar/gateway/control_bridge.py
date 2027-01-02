#!/usr/bin/env python3
"""Connects the hangar gateway to VEXAR Control (the operations system in the cloud).

    python control_bridge.py bridge.json      {"control": "https://...", "key": "...", "rc": "http://127.0.0.1:8444", "admin_token": "...", "keep": "bridge_laps.jsonl"}

Once a second it sends laps and car health up, and reads which heat is running. It only calls out: nothing in the hangar is open to the internet.
Coming down there are two things and no others:
  - a heat was started in VEXAR Control: the gateway's lap count starts from zero
  - a red flag was raised there: every car is stopped. It can never lift a red flag and never drive a car. That is done beside the track only.
The cloud is not the safety stop. If the internet is down the race and the timing go on here, and the laps wait in "keep" until they are accepted.
"""
import asyncio, json, os, sys, time
import aiohttp

NUM = (int, float)


def car_health(c):
    n = lambda k: c.get(k) if isinstance(c.get(k), NUM) else None
    return {"id": str(c["car"]), "driver": bool(c.get("driver")), "link": bool(c.get("car_link")), "fw": c.get("fw"), "fps": n("fps"), "battery_v": n("bat"),
            "rssi": n("rssi"), "rtt_p50": n("internet_rtt_p50"), "rtt_p95": n("internet_rtt_p95")}


class Bridge:
    def __init__(self, cfg, http):
        self.cfg, self.http, self.session, self.wait, self.sent, self.red_seen = cfg, http, None, {}, set(), False
        self.admin = {"X-Admin": cfg["admin_token"]}
        self.file = cfg.get("keep", "bridge_laps.jsonl")
        try:                                              # laps of a run that ended while the internet was down
            for line in open(self.file):
                o = json.loads(line)
                self.wait.pop(o["done"], None) if "done" in o else self.wait.__setitem__(o["uid"], o)
        except FileNotFoundError:
            pass

    def note(self, o):
        with open(self.file, "a") as f:
            f.write(json.dumps(o) + "\n")
            f.flush()

    async def rc(self, method, path, body=None):
        async with self.http.request(method, self.cfg["rc"] + path, headers=self.admin, json=body) as r:
            r.raise_for_status()
            return await r.json()

    async def once(self):
        st = await self.rc("GET", "/rc/status")
        laps = (await self.rc("GET", "/rc/laps"))["laps"]
        if self.session:
            for x in laps:
                uid = "%s:%s:%d" % (self.session, x["car"], x["lap"])
                if uid not in self.wait and uid not in self.sent:
                    self.wait[uid] = {"uid": uid, "session": self.session, **{k: x[k] for k in ("car", "lap", "lap_ms", "at_ms", "clock_error_ms")}}
                    self.note(self.wait[uid])
        body = {"v": 1, "sent_at": time.time(), "red_flag": st["red_flag"], "cars": [car_health(c) for c in st["cars"]], "laps": list(self.wait.values())[:200]}
        async with self.http.post(self.cfg["control"].rstrip("/") + "/api/public/hangar", json=body, headers={"Authorization": "Bearer " + self.cfg["key"]},
                                  allow_redirects=False, timeout=aiohttp.ClientTimeout(total=4)) as r:
            if r.status != 200:
                raise RuntimeError("VEXAR Control answered %d" % r.status)
            o = await r.json()
        for uid in o.get("accepted", []):
            if self.wait.pop(uid, None):
                self.sent.add(uid)
                self.note({"done": uid})
        stop = o.get("stop") is True
        if stop and not self.red_seen:                    # once for each flag raised there, so a flag lifted beside the track stays lifted
            await self.rc("POST", "/rc/flag", {"red": True})
        self.red_seen = stop
        s = o.get("session") or {}
        if s.get("state") == "running" and s.get("id") and s["id"] != self.session:
            await self.rc("POST", "/rc/session", {})
            self.session = str(s["id"])
        return o

    async def run(self):
        bad = 0
        while True:
            t = time.monotonic()
            try:
                await self.once()
                if bad:
                    print("bridge: connected again, %d laps waiting" % len(self.wait))
                bad = 0
            except (aiohttp.ClientError, asyncio.TimeoutError, RuntimeError, ValueError, KeyError) as e:
                bad += 1
                if bad in (1, 10) or bad % 60 == 0:
                    print("bridge: no connection (%s). The race goes on, %d laps waiting" % (type(e).__name__ if not isinstance(e, RuntimeError) else e, len(self.wait)))
            await asyncio.sleep(max(0.05, 1 - (time.monotonic() - t)))


async def main():
    cfg = json.load(open(sys.argv[1]))
    cfg["key"] = os.environ.get("VEXAR_CONTROL_KEY", cfg.get("key", ""))
    if not cfg["control"].startswith("https://") and "127.0.0.1" not in cfg["control"]:
        sys.exit("control must be https")
    async with aiohttp.ClientSession(trust_env=True) as http:
        await Bridge(cfg, http).run()


if __name__ == "__main__":
    asyncio.run(main())
