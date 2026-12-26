import { describe, it as test } from "node:test";
import assert from "node:assert/strict";
import { raceAppData } from "./race-app-data";
import type { RacingData } from "./racing-types";

const empty = {
  locations: [],
  cars: [],
  races: [],
  prizes: [],
  laps: [],
  penalties: [],
  grids: {},
  entries: [],
  profile: null,
} as unknown as RacingData;
const race = (id: string, o: object = {}) => ({
  id,
  name: id,
  starts_at: "2026-12-30T18:00:00Z",
  status: "open",
  results_published: false,
  ...o,
});
const driver = (driver_id: string, car_number: number, grid_position: number) => ({
  driver_id,
  callsign: driver_id.toUpperCase(),
  car_number,
  grid_position,
});

describe("race app data", () => {
  test("an empty league invents nothing", () => {
    assert.deepEqual(raceAppData(empty, false, "en"), { signedIn: false, staff: false, races: [] });
  });
  test("the countdown is only for a race this driver entered", () => {
    const data = {
      ...empty,
      races: [race("a"), race("b", { starts_at: "2026-12-31T18:00:00Z" })],
      grids: { a: [], b: [driver("me", 7, 3)] },
      entries: [{ race_id: "b", driver_id: "me", status: "registered" }],
      profile: { id: "me", callsign: "ME", car_number: 7 },
    } as unknown as RacingData;
    const x = raceAppData(data, true, "he");
    assert.deepEqual(x.next, {
      id: "b",
      name: "b",
      at: Date.parse("2026-12-31T18:00:00Z"),
      pos: 3,
    });
    assert.deepEqual(
      x.races.map((r) => r.id),
      ["a", "b"],
    );
    const out = { ...data, entries: [{ race_id: "b", driver_id: "me", status: "withdrawn" }] };
    assert.equal(raceAppData(out as unknown as RacingData, true, "he").next, undefined);
  });
  test("the table holds published results only", () => {
    const laps = ["x", "me"].map((driver_id, i) => ({
      race_id: "a",
      driver_id,
      lap_no: 1,
      time_ms: 34000 + i,
      deleted: false,
    }));
    const data = (results_published: boolean) =>
      ({
        ...empty,
        races: [race("a", { status: "finished", results_published })],
        grids: { a: [driver("x", 5, 2), driver("me", 7, 3)] },
        laps,
        profile: { id: "me", callsign: "ME", car_number: 7 },
      }) as unknown as RacingData;
    assert.equal(raceAppData(data(false), true, "en").table, undefined);
    assert.deepEqual(raceAppData(data(true), true, "en").table, [
      ["5", "X", "X", 25, 0],
      ["7", "ME", "ME", 18, 1],
    ]);
  });
});
