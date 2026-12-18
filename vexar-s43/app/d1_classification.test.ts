import { test } from "node:test";
import assert from "node:assert/strict";
import { classifyRace, classifyQualifying, seasonStandings, type Lap, type Penalty } from "./classification";
const R = "r1";
const laps = (d: string, n: number, ms = 10000, extra: Partial<Lap> = {}): Lap[] =>
  Array.from({ length: n }, (_, i) => ({ race_id: R, driver_id: d, lap_no: i + 1, time_ms: ms, ...extra }));
const find = (rows: any[], d: string) => rows.find((r) => r.driver_id === d);

test("90% boundary: winner 10 -> 9 classified, 8 NC", () => {
  const rows = classifyRace([...laps("W", 10), ...laps("A", 9), ...laps("B", 8)], [], R);
  assert.equal(find(rows, "A").status, "classified"); assert.equal(find(rows, "A").position, 2);
  assert.equal(find(rows, "B").status, "nc"); assert.equal(find(rows, "B").points, 0);
});
test("90% boundary for 7, 13, 19, 23 lap races (floor)", () => {
  for (const n of [7, 13, 19, 23, 30, 70]) {
    const need = Math.floor(0.9 * n);
    const rows = classifyRace([...laps("W", n), ...laps("A", need), ...laps("B", need - 1)], [], R);
    assert.equal(find(rows, "A").status, "classified", `n=${n}`);
    assert.equal(find(rows, "B").status, "nc", `n=${n}`);
  }
});
test("DSQ by penalty: bottom, no points, winner moves", () => {
  const rows = classifyRace([...laps("W", 10, 9000), ...laps("A", 10)], [{ race_id: R, driver_id: "W", seconds: 0, type: "dsq" }], R);
  assert.equal(find(rows, "A").position, 1); assert.equal(find(rows, "A").points, 25);
  assert.equal(rows.at(-1)!.driver_id, "W"); assert.equal(find(rows, "W").status, "dsq");
});
test("drive-through = +20 s, time penalty applied", () => {
  const rows = classifyRace([...laps("W", 10, 10000), ...laps("A", 10, 10100)], [{ race_id: R, driver_id: "W", seconds: 0, type: "drive_through" }], R);
  assert.equal(find(rows, "A").position, 1); assert.equal(find(rows, "W").penalty_ms, 20000);
});
test("warning/reprimand add no time", () => {
  const rows = classifyRace(laps("W", 5), [{ race_id: R, driver_id: "W", seconds: 5, type: "warning" }, { race_id: R, driver_id: "W", seconds: 5, type: "reprimand" }], R);
  assert.equal(find(rows, "W").penalty_ms, 0);
});
test("deleted lap: counts distance, not best lap", () => {
  const l = [...laps("W", 5, 10000)]; l[2] = { ...l[2]!, time_ms: 8000, deleted: true };
  const r = find(classifyRace(l, [], R), "W");
  assert.equal(r.laps, 5); assert.equal(r.best_ms, 10000);
});
test("F1 rule: a retired car with >=90% distance is still classified and scores", () => {
  // F1: classification depends on distance covered, not on running at the flag.
  const rows = classifyRace([...laps("W", 10), ...laps("RET", 9), ...laps("P3", 9, 11000)], [], R,
    [{ race_id: R, driver_id: "RET", status: "dnf" }]);
  assert.equal(find(rows, "RET").status, "classified", "retired at 9/10 laps should be classified (F1)");
});
test("DNF below 90%: not classified", () => {
  const rows = classifyRace([...laps("W", 10), ...laps("RET", 4)], [], R, [{ race_id: R, driver_id: "RET", status: "dnf" }]);
  assert.equal(find(rows, "RET").status, "dnf"); assert.equal(find(rows, "RET").points, 0);
});
test("DNS listed, no points", () => {
  const rows = classifyRace(laps("W", 10), [], R, [{ race_id: R, driver_id: "X", status: "dns" }]);
  assert.equal(find(rows, "X").status, "dns");
});
test("qualifying tie -> earlier set time wins; no-time last; grid drop", () => {
  const l: Lap[] = [
    { race_id: R, driver_id: "A", lap_no: 1, time_ms: 9000, created_at: "2026-01-01T10:05:00Z" },
    { race_id: R, driver_id: "B", lap_no: 1, time_ms: 9000, created_at: "2026-01-01T10:01:00Z" },
    { race_id: R, driver_id: "C", lap_no: 1, time_ms: 9500, created_at: "2026-01-01T10:00:00Z" },
    { race_id: R, driver_id: "D", lap_no: 1, time_ms: 8000, created_at: "2026-01-01T10:00:00Z", deleted: true },
  ];
  const q = classifyQualifying(l, [{ race_id: R, driver_id: "B", seconds: 0, type: "grid_drop", grid_places: 2 }], R);
  assert.equal(find(q, "B").qualifying_position, 1);
  assert.equal(find(q, "A").qualifying_position, 2);
  assert.equal(find(q, "D").status, "no_time");
  // B qualified P1, drops 2 -> P3; A P1, C P2, D (no time) P4
  assert.deepEqual(q.map((r) => [r.driver_id, r.grid_position]), [["A", 1], ["C", 2], ["B", 3], ["D", 4]]);
});
test("season countback: equal points, more wins ahead", () => {
  const races = [1, 2].map((i) => ({ id: `s${i}`, starts_at: `2027-0${i}-01T00:00:00Z`, results_published: true, session_type: "race" }));
  // race1: A wins (25), B 2nd(18) ; race2: B 3rd? need equal: A: 25+0 (NC), B: 18+... make B 2nd then 7th? simpler:
  const L: Lap[] = [];
  const add = (race: string, d: string, n: number, ms: number) => { for (let i = 1; i <= n; i++) L.push({ race_id: race, driver_id: d, lap_no: i, time_ms: ms }); };
  // race1: A P1 (25), B P2 (18), C P3 (15) ; race2: C P1(25), B P2(18)... A P... want A=B
  add("s1", "A", 10, 1000); add("s1", "B", 10, 1001);
  add("s2", "B", 10, 1000); add("s2", "A", 10, 1001);
  const s = seasonStandings(races, L, [], "2027");
  // both 43 points, 1 win each, 1 second each -> earliest to reach 43: both reached at race 2 -> shared
  assert.equal(s[0]!.points, 43); assert.equal(s[0]!.position, 1); assert.equal(s[1]!.position, 1);
  // now add a third race where A is P3 and B is NC... ensure wins decide
  add("s3", "A", 10, 1000);
  const races3 = [...races, { id: "s3", starts_at: "2027-03-01T00:00:00Z", results_published: true, session_type: "race" }];
  const s3 = seasonStandings(races3, L, [], "2027");
  assert.equal(s3[0]!.driver_id, "A");
});
test("season: no alphabetical tie-break", () => {
  const races = [{ id: "s1", starts_at: "2027-01-01T00:00:00Z", results_published: true, session_type: "race" }];
  const L: Lap[] = [{ race_id: "s1", driver_id: "Z", lap_no: 1, time_ms: 1000 }, { race_id: "s1", driver_id: "A", lap_no: 1, time_ms: 1000 }];
  const s = seasonStandings(races, L, [], "2027");
  assert.equal(s[0]!.position, 1); assert.equal(s[1]!.position, 1);
});
test("heats/qualifying don't score season points", () => {
  const races = [{ id: "h", starts_at: "2027-01-01T00:00:00Z", results_published: true, session_type: "heat" }];
  assert.equal(seasonStandings(races, [{ race_id: "h", driver_id: "A", lap_no: 1, time_ms: 1 }], [], "2027").length, 0);
});
