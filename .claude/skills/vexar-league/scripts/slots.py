#!/usr/bin/env python3
"""VEXAR free-drive slot allocation for one day.

Input JSON:
{"open": "16:00", "close": "20:00", "cars": ["C1","C2"],
 "users": [{"id": "u1", "plan": "free"|"amateur"|"pro"|"elite", "age": 15, "guardian_consent": true}],
 "bookings": [{"user": "u1", "car": "C1", "at": "16:00", "hours_ahead": 30}],   # paid plans only

 "standby": [{"user": "u2", "arrived": "16:02"}]}                # in arrival order
Output: the day's slot table and who drives when. Rules: references/access.md.
"""
import json, sys

SESSION, TURN = 5, 3
# v0.3 tiers (references/tiers.md); "racer" is the v0.2 name of Amateur
# free drive is the same for every paid tier; the tiers differ in included track hours (tiers.md)
CAP = {"free": 2, "amateur": 4, "racer": 4, "pro": 4, "elite": 4}
BOOK_AHEAD_H = {"amateur": 24, "racer": 24, "pro": 24, "elite": 24}
TIER_OF_PLAN = {"amateur": "Amateur", "racer": "Amateur", "pro": "Pro", "elite": "Elite"}


def mins(hhmm):
    h, m = map(int, hhmm.split(":")); return h * 60 + m


def hhmm(x):
    return f"{x // 60:02d}:{x % 60:02d}"


def can_drive(u):
    return u.get("age", 99) >= 18 or bool(u.get("guardian_consent"))


def slots(open_, close, cars):
    out, t = [], mins(open_)
    while t + SESSION <= mins(close):
        out += [{"car": c, "at": hhmm(t), "user": None, "kind": None} for c in cars]
        t += SESSION + TURN
    return out


def allocate(day):
    users = {u["id"]: u for u in day["users"]}
    table = slots(day["open"], day["close"], day["cars"])
    used = {u: 0 for u in users}
    rejected = []
    for b in day.get("bookings", []):
        u = users.get(b["user"])
        s = next((s for s in table if s["car"] == b["car"] and s["at"] == b["at"]), None)
        why = None
        if not u: why = "unknown user"
        elif u["plan"] not in BOOK_AHEAD_H: why = "booking needs a paid plan"
        elif b.get("hours_ahead", 0) > BOOK_AHEAD_H[u["plan"]]: why = "booked too far ahead for this plan"
        elif not can_drive(u): why = "guardian consent missing"
        elif s is None or s["user"]: why = "slot not available"
        elif used[u["id"]] >= CAP[u["plan"]]: why = "daily cap reached"
        if why: rejected.append({**b, "why": why}); continue
        s.update(user=u["id"], kind="booked"); used[u["id"]] += 1
    queue = sorted(day.get("standby", []), key=lambda q: mins(q["arrived"]))
    for q in queue:
        u = users.get(q["user"])
        if not u or not can_drive(u):
            rejected.append({**q, "why": "guardian consent missing" if u else "unknown user"}); continue
        if used[u["id"]] >= CAP[u["plan"]]:
            rejected.append({**q, "why": "daily cap reached"}); continue
        busy = {s["at"] for s in table if s["user"] == u["id"]}
        s = next((s for s in table if s["user"] is None and mins(s["at"]) >= mins(q["arrived"]) and s["at"] not in busy), None)
        if s is None:
            rejected.append({**q, "why": "no open slot left today"}); continue
        s.update(user=u["id"], kind="standby"); used[u["id"]] += 1
    return {"slots": table, "rejected": rejected, "sessions": used}


def race_eligible(u, cash_prize=False, legal_ok=False, tier=None):
    """League race entry: a paid plan, and only the round of the driver's own tier; cash-prize races also need
    18+ and the legal sign-off."""
    if u.get("plan") not in TIER_OF_PLAN: return False, "a paid plan is required"
    if tier is not None and TIER_OF_PLAN[u["plan"]] != tier: return False, "a driver races only their own tier"
    if not can_drive(u): return False, "guardian consent missing"
    if cash_prize and not legal_ok: return False, "cash prizes pending legal review"
    if cash_prize and u.get("age", 0) < 18: return False, "cash-prize races are 18+"
    return True, ""


if __name__ == "__main__":
    r = allocate(json.load(open(sys.argv[1])))
    for s in r["slots"]:
        print(s["at"], s["car"], s["user"] or "-", s["kind"] or "")
    for x in r["rejected"]:
        print("rejected:", x)
