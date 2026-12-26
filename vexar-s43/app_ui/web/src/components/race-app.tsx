import { useEffect, useMemo, useRef, useState } from "react";
import { useQuery, useSuspenseQuery } from "@tanstack/react-query";
import { useRouter } from "@tanstack/react-router";
import { useDriverAuth } from "@/components/driver-auth";
import { useLanguage } from "@/components/language-provider";
import { raceAppData } from "@/lib/race-app-data";
import { driverQuery, publicRacingQuery } from "@/lib/racing-queries";
import type { RaceApp as App, RaceAppPage } from "@/race-app/app";
import "@/race-app/style.css";

/** Routes the race app draws itself, full screen. Every other route uses the normal shell. */
export const RACE_APP_ROUTES: Record<string, string> = {
  "/": "home",
  "/live": "race",
  "/progress": "rank",
  "/me": "me",
  "/drive": "drive:race",
  "/try": "drive:solo",
};
const PATHS: Record<RaceAppPage, string> = {
  home: "/",
  race: "/live",
  rank: "/progress",
  me: "/me",
  drive: "/drive",
};
const ASSETS = "/race-app";
/** Bump when a file in public/race-app changes, so phones do not keep the old one. */
const ASSETS_VERSION = "2";
const asset = (name: string) => `${ASSETS}/${name}?v=${ASSETS_VERSION}`;

// One app for the whole visit: the 3D track is loaded once and stays in memory between routes.
const hooks: {
  page: (page: RaceAppPage) => void;
  nav: (path: string) => void;
  lang: (language: "en" | "he") => void;
} = { page: () => {}, nav: () => {}, lang: () => {} };
let single: Promise<App> | null = null;
function getApp(language: "en" | "he") {
  single ??= (async () => {
    const [{ create }, lap, vis] = await Promise.all([
      import("@/race-app/app.js"),
      import("@/race-app/lap.json"),
      import("@/race-app/cam_vis.json"),
    ]);
    return create({
      lap: lap.default,
      vis: vis.default,
      img: {
        low: asset("low.jpg"),
        live: asset("live.jpg"),
        win: asset("win.jpg"),
        logo: asset("logo.webp"),
      },
      load: async () => {
        const get = async (name: string) => {
          const r = await fetch(asset(name));
          if (!r.ok) throw new Error(`${name}: ${r.status}`);
          return r;
        };
        const [meta, bytes] = await Promise.all([
          get("track3d.json").then((r) => r.json() as Promise<unknown>),
          get("track3d.bin").then((r) => r.arrayBuffer()),
        ]);
        return { meta, bytes };
      },
      lang: language,
      onPage: (p) => hooks.page(p),
      onLang: (l) => hooks.lang(l),
      nav: (path) => hooks.nav(path),
    });
  })();
  single.catch(() => {
    single = null;
  });
  return single;
}

export function RaceApp({ path }: { path: string }) {
  const router = useRouter();
  const { language, setLanguage, t } = useLanguage();
  const { driver } = useDriverAuth();
  const { data: shared } = useSuspenseQuery(publicRacingQuery);
  const { data: own } = useQuery({ ...driverQuery(driver?.id ?? ""), enabled: Boolean(driver) });
  const at = useRef<HTMLDivElement>(null);
  const [app, setApp] = useState<App | null>(null);
  const [failed, setFailed] = useState(false);
  const page = RACE_APP_ROUTES[path] ?? "home";
  const now = useRef({ path, page, language });
  now.current = { path, page, language };
  const data = useMemo(
    () => raceAppData(driver && own ? { ...shared, ...own } : shared, Boolean(driver), language),
    [shared, own, driver, language],
  );
  const latest = useRef(data);
  latest.current = data;

  hooks.lang = setLanguage;
  hooks.nav = (to) => router.history.push(to);
  hooks.page = (p) => {
    const here = now.current.path;
    if (p === "drive" && (here === "/drive" || here === "/try")) return;
    const to = PATHS[p];
    if (to === here) return;
    // Leaving the wheel replaces it in the history, so Back never restarts a heat.
    if (here === "/drive" || here === "/try") router.history.replace(to);
    else router.history.push(to);
  };

  useEffect(() => {
    let alive = true;
    let mounted: App | null = null;
    getApp(now.current.language).then(
      (a) => {
        if (!alive || !at.current) return;
        mounted = a;
        a.lang(now.current.language);
        a.set(latest.current);
        a.attach(at.current, now.current.page);
        setApp(a);
      },
      (e: unknown) => {
        console.error(e);
        if (alive) setFailed(true);
      },
    );
    return () => {
      alive = false;
      mounted?.detach();
    };
  }, []);
  useEffect(() => app?.show(page), [app, page]);
  useEffect(() => app?.set(data), [app, data]);
  useEffect(() => app?.lang(language), [app, language]);

  return (
    <div ref={at} className="fixed inset-0 bg-background">
      <h1 className="sr-only">VEXAR</h1>
      {failed && (
        <div className="flex h-full flex-col items-center justify-center gap-4 px-6 text-center">
          <p className="text-base font-semibold">{t("error")}</p>
          <button
            type="button"
            className="min-h-11 rounded-2xl bg-primary px-6 font-bold text-primary-foreground"
            onClick={() => location.reload()}
          >
            {t("retry")}
          </button>
        </div>
      )}
    </div>
  );
}
