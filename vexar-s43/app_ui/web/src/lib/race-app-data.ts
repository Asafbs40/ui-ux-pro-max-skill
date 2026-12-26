// Real league data in the shape the race app shows. Nothing is invented here: no race means no countdown, no published results means no table.
import type { RaceAppData } from "../race-app/app";
import { entryStates, seasonStandings } from "./classification";
import type { RacingData } from "./racing-types";

export function raceAppData(
  data: RacingData,
  signedIn: boolean,
  language: "en" | "he",
): RaceAppData {
  const me = data.profile;
  const upcoming = data.races
    .filter((r) => r.status === "open" || r.status === "locked" || r.status === "live")
    .sort((a, b) => a.starts_at.localeCompare(b.starts_at));
  const next = upcoming.find(
    (r) =>
      me &&
      data.entries.some(
        (e) => e.race_id === r.id && e.driver_id === me.id && e.status !== "withdrawn",
      ),
  );
  const slot = next ? (data.grids[next.id] ?? []).find((g) => g.driver_id === me?.id) : undefined;
  const when = new Intl.DateTimeFormat(language === "he" ? "he-IL" : "en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
  });
  const published = data.races.filter((r) => r.results_published);
  const season = published
    .map((r) => r.starts_at.slice(0, 4))
    .sort()
    .at(-1);
  const drivers = Object.values(data.grids).flat();
  const table = season
    ? seasonStandings(published, data.laps, data.penalties, season, entryStates(data.grids))
        .slice(0, 8)
        .map((s): [string, string, string, number, 0 | 1] => {
          const d = drivers.find((g) => g.driver_id === s.driver_id);
          const name = d?.callsign ?? "—";
          return [
            String(d?.car_number ?? "—"),
            name,
            name,
            s.points,
            s.driver_id === me?.id ? 1 : 0,
          ];
        })
    : [];
  return {
    signedIn,
    staff: data.roles?.some((r) => r === "admin" || r === "marshal") ?? false,
    ...(me ? { name: me.callsign } : {}),
    ...(me?.car_number != null ? { num: String(me.car_number) } : {}),
    ...(next
      ? {
          next: {
            id: next.id,
            name: next.name,
            at: new Date(next.starts_at).getTime(),
            ...(slot?.grid_position ? { pos: slot.grid_position } : {}),
          },
        }
      : {}),
    races: upcoming.map((r) => ({
      id: r.id,
      name: r.name,
      when: when.format(new Date(r.starts_at)),
    })),
    ...(table.length ? { table } : {}),
  };
}
