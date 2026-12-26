import { Link, useRouterState } from "@tanstack/react-router";
import { ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useLanguage } from "./language-provider";
import { LanguageSwitch } from "./foundation-screens";
import { InfoSheet } from "./remote-ui";
import { BrandLogo } from "./brand-logo";

// The same four tabs, icons and order as the race app (src/race-app/app.js).
const tabs = [
  { to: "/", key: "tabHome", d: '<path d="M3 11 12 4l9 7v9H3z"/>', under: [] },
  { to: "/live", key: "tabRace", d: '<path d="M5 21V4h13l-3 4.5 3 4.5H5"/>', under: ["/race"] },
  {
    to: "/progress",
    key: "tabProgress",
    d: '<path d="M4 20v-7h5v7M9 20V5h6v15M15 20v-10h5v10"/>',
    under: ["/results", "/league", "/prizes"],
  },
  {
    to: "/me",
    key: "tabMe",
    d: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-5 4-7 8-7s7 2 8 7"/>',
    under: ["/profile", "/auth", "/control", "/shop", "/locations"],
  },
] as const;
const links = [
  { to: "/race", key: "races" },
  { to: "/results", key: "results" },
  { to: "/league", key: "howLeagueWorks" },
  { to: "/locations", key: "locations" },
  { to: "/prizes", key: "prizes" },
  { to: "/shop", key: "takeHome" },
  { to: "/control", key: "control" },
] as const;

export function VexarNav() {
  const { t } = useLanguage();
  const path = useRouterState({ select: (s) => s.location.pathname });
  return (
    <>
      <header className="remote-header sticky top-0 z-40 bg-background/95">
        <div className="flex min-h-14 items-center gap-3 px-[22px]">
          <Link to="/" aria-label={t("home")} className="flex min-h-12 min-w-0 flex-1 items-center">
            <BrandLogo mark="lockup" eager className="h-9" />
          </Link>
          <InfoSheet title="more" summary="more" compact>
            <div className="divide-y divide-border">
              {links.map(({ to, key }) => (
                <Link
                  key={to}
                  to={to}
                  className="flex min-h-14 items-center justify-between text-[17px] font-semibold text-foreground"
                >
                  {t(key)}
                  <ChevronRight className="direction-icon h-5 w-5 text-muted-foreground" />
                </Link>
              ))}
              <div className="pt-5">
                <LanguageSwitch />
              </div>
              <div className="mt-5 pt-5">
                <Button asChild className="min-h-[62px] w-full text-xl font-extrabold italic">
                  <Link to="/drive">{t("goRace")}</Link>
                </Button>
              </div>
            </div>
          </InfoSheet>
        </div>
      </header>
      <nav
        className="remote-bottom fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/95"
        aria-label={t("remoteRacing")}
      >
        <div className="mx-auto flex h-20 max-w-[520px] justify-around">
          {tabs.map(({ to, key, d, under }) => {
            const active = path === to || under.some((p) => path.startsWith(p));
            return (
              <Link
                key={to}
                to={to}
                aria-label={t(key)}
                aria-current={active ? "page" : undefined}
                className={`grid h-[60px] w-16 place-items-center ${active ? "text-primary" : "text-muted-foreground"}`}
              >
                <svg
                  viewBox="0 0 24 24"
                  aria-hidden
                  className="h-[26px] w-[26px] fill-none stroke-current stroke-2 [stroke-linecap:round] [stroke-linejoin:round]"
                  dangerouslySetInnerHTML={{ __html: d }}
                />
              </Link>
            );
          })}
        </div>
      </nav>
    </>
  );
}
