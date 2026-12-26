import { Link } from "@tanstack/react-router";
import { Gamepad2 } from "lucide-react";
import { useLanguage } from "./language-provider";
import { ChamferCard, SectionHead, StripeDivider } from "./racing-ui";
import type { TextKey } from "@/lib/dictionary";
import { DEMO_TEAMS } from "@/lib/teams";
import { BrandLogo } from "./brand-logo";
const steps: { title: TextKey; line: TextKey }[] = [
  { title: "ladderTryout", line: "ladderTryoutLine" },
  { title: "ladderRaceNight", line: "ladderRaceNightLine" },
  { title: "ladderGrandPrix", line: "ladderGrandPrixLine" },
  { title: "ladderFinal", line: "ladderFinalLine" },
];
export function LeagueLadder({ showLink = false }: { showLink?: boolean }) {
  const { t } = useLanguage();
  return (
    <section aria-label={t("ladderTitle")}>
      <SectionHead
        title={t("ladderTitle")}
        extra={
          showLink ? (
            <Link
              to="/league"
              className="flex min-h-11 items-center text-[12.5px] font-bold text-secondary"
            >
              {t("howLeagueWorks")}
            </Link>
          ) : undefined
        }
      />
      <ol className="space-y-2">
        {steps.map((s, i) => (
          <li key={s.title}>
            <ChamferCard>
              <div className="flex items-start gap-3 px-4 py-3">
                <span
                  dir="ltr"
                  className={`shrink-0 font-mono text-sm font-bold tabular-nums ${i === steps.length - 1 ? "text-primary" : "text-secondary"}`}
                >
                  {String(i + 1).padStart(2, "0")}
                </span>
                <span className="min-w-0">
                  <span className="block font-display text-sm font-bold">{t(s.title)}</span>
                  <span className="block text-[12.5px] text-muted-foreground">{t(s.line)}</span>
                </span>
              </div>
            </ChamferCard>
          </li>
        ))}
      </ol>
    </section>
  );
}
/** The two demo teams. Colour is always paired with the team code, never colour alone. */
function DemoTeams() {
  const { t } = useLanguage();
  return (
    <section aria-label={t("teamsTitle")}>
      <SectionHead
        title={t("teamsTitle")}
        extra={
          <span className="border border-secondary/60 px-2 py-1 font-mono text-[11px] font-bold tracking-wider text-secondary">
            {t("demoTag")}
          </span>
        }
      />
      <div className="flex items-center gap-4">
        <BrandLogo mark="badge" className="h-16" />
        <ul className="min-w-0 flex-1 space-y-2">
          {DEMO_TEAMS.map((team) => (
            <li key={team.id}>
              <ChamferCard>
                <div className="flex min-h-11 items-center gap-3 px-3 py-2">
                  <span
                    dir="ltr"
                    translate="no"
                    className={`chamfer-sm flex h-7 w-10 shrink-0 items-center justify-center font-mono text-[11px] font-black ${
                      team.colour === "volt"
                        ? "bg-volt text-background"
                        : "bg-signal-blue text-background"
                    }`}
                  >
                    {team.code}
                  </span>
                  <span
                    translate="no"
                    dir="ltr"
                    className="min-w-0 truncate font-display text-sm font-bold"
                  >
                    {team.name}
                  </span>
                </div>
              </ChamferCard>
            </li>
          ))}
        </ul>
      </div>
      <p className="mt-3 text-[12.5px] leading-relaxed text-muted-foreground">
        {t("teamsDemoNote")}
      </p>
    </section>
  );
}
export function TryButton({ className = "" }: { className?: string }) {
  const { t } = useLanguage();
  return (
    <Link
      to="/try"
      className={`press flex min-h-[62px] items-center justify-center gap-2 rounded-lg bg-primary px-5 text-xl font-extrabold italic text-primary-foreground ${className}`}
    >
      <Gamepad2 className="h-5 w-5" />
      {t("trySimulator")}
    </Link>
  );
}
export function LeagueScreen() {
  const { t } = useLanguage();
  return (
    <main className="px-[22px] pb-6 pt-3">
      <h1 className="text-[40px] font-extrabold leading-[1.02] tracking-[-0.02em] rtl:tracking-normal">
        {t("howLeagueWorks")}
      </h1>
      <p className="mt-2 text-sm text-muted-foreground">{t("leaguePitch")}</p>
      <StripeDivider className="mt-4" />
      <LeagueLadder />
      <DemoTeams />
      <TryButton className="mt-6" />
    </main>
  );
}
