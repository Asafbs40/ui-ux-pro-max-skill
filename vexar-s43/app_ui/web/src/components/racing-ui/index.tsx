// VEXAR racing design system: shared broadcast-style building blocks.
import { useEffect, useRef, useState, type ElementType, type ReactNode } from "react";
import { Star } from "lucide-react";
import { useLanguage } from "@/components/language-provider";
import type { SectorMark } from "@/lib/drive/car-link";
import { flagEmoji } from "@/lib/timing";
import { cn } from "@/lib/utils";

export function ChamferCard({
  children,
  className,
  as: As = "div",
  accent = false,
}: {
  children: ReactNode;
  className?: string;
  as?: ElementType;
  accent?: boolean;
}) {
  return (
    <As
      className={cn(
        "relative chamfer bg-card",
        accent && "ring-1 ring-inset ring-primary/60",
        className,
      )}
    >
      <div className="relative h-full">{children}</div>
    </As>
  );
}

export function StripeDivider({ className }: { className?: string }) {
  return <div aria-hidden className={cn("stripe-thin h-[3px] w-full opacity-80", className)} />;
}

/**
 * Chamfered carbon chip for cockpit readouts sitting over the camera view.
 * Deliberately opaque enough to stay readable on a moving track.
 */
export function HudPanel({
  children,
  className,
  tone = "default",
}: {
  children: ReactNode;
  className?: string;
  tone?: "default" | "alert" | "accent";
}) {
  return (
    <div
      className={cn(
        "chamfer-sm carbon-weave border bg-background/85 px-2.5 py-1.5",
        tone === "alert"
          ? "border-destructive/60"
          : tone === "accent"
            ? "border-secondary/50"
            : "border-border",
        className,
      )}
    >
      {children}
    </div>
  );
}

/** Centre-out segmented meter for throttle and steering, range -100..100. */
export function SegmentMeter({
  label,
  value,
  segments = 12,
  className,
  compactLabel = false,
  tone = "brand",
}: {
  /** "pedal" paints forward green and reverse/brake red, as on the driving HUD. */
  tone?: "brand" | "pedal";
  label: string;
  value: number;
  segments?: number;
  className?: string;
  /** Drop the text label on narrow portrait screens where it is already labelled elsewhere. */
  compactLabel?: boolean;
}) {
  const v = Math.max(-100, Math.min(100, Number.isFinite(value) ? value : 0));
  const half = Math.floor(segments / 2);
  const filled = Math.round((Math.abs(v) / 100) * half);
  const positive = v >= 0;
  return (
    <div dir="ltr" className={cn("flex items-center gap-1.5", className)}>
      <span
        className={cn(
          "w-16 shrink-0 truncate font-mono text-[11px] font-bold uppercase text-muted-foreground",
          compactLabel && "portrait:hidden",
        )}
      >
        {label}
      </span>
      <span
        className="flex flex-1 items-center gap-[2px]"
        role="img"
        aria-label={`${label} ${Math.round(v)}`}
      >
        {Array.from({ length: segments }, (_, i) => {
          const idx = i - half;
          const on = positive ? idx >= 0 && idx < filled : idx < 0 && idx >= -filled;
          return (
            <span
              key={i}
              className={cn(
                "h-2.5 flex-1",
                on
                  ? tone === "pedal"
                    ? positive
                      ? "bg-sector-green"
                      : "bg-destructive"
                    : positive
                      ? "bg-primary"
                      : "bg-secondary"
                  : "bg-muted",
              )}
            />
          );
        })}
      </span>
      <span className="w-8 shrink-0 text-end font-mono text-[11px] tabular-nums text-muted-foreground">
        {Math.round(v)}
      </span>
    </div>
  );
}

/** Purple fastest-lap marker: colour plus a symbol, never colour alone. */
export function FastestLapFlag({ text = "FL" }: { text?: string }) {
  const { t } = useLanguage();
  return (
    <span
      dir="ltr"
      aria-label={t("fastestLap")}
      className="inline-flex shrink-0 items-center gap-0.5 bg-sector-purple px-1 font-mono text-[11px] font-bold text-foreground"
    >
      <span aria-hidden>◆</span>
      {text}
    </span>
  );
}

export function NumberPlate({
  n,
  size = "md",
  tone = "default",
}: {
  n: number | null;
  size?: "sm" | "md" | "lg";
  tone?: "default" | "primary";
}) {
  const dims = {
    sm: "h-7 min-w-9 text-sm",
    md: "h-9 min-w-11 text-lg",
    lg: "h-14 min-w-16 text-[30px]",
  }[size];
  return (
    <span
      dir="ltr"
      translate="no"
      aria-label={n == null ? undefined : `#${n}`}
      className={cn(
        "chamfer-sm inline-flex shrink-0 items-center justify-center px-1.5 font-display font-black tabular-nums leading-none italic",
        tone === "primary" ? "bg-primary text-primary-foreground" : "bg-muted text-foreground",
        dims,
      )}
    >
      {n ?? "—"}
    </span>
  );
}

export function FlagBadge({ country }: { country: string | null | undefined }) {
  const emoji = flagEmoji(country);
  if (!country) return null;
  return (
    <span
      dir="ltr"
      className="inline-flex shrink-0 items-center gap-1 font-mono text-[11px] font-bold text-muted-foreground"
      aria-label={country.toUpperCase()}
    >
      {emoji && (
        <span aria-hidden className="text-sm leading-none">
          {emoji}
        </span>
      )}
      {country.toUpperCase()}
    </span>
  );
}

const sectorStyle: Record<
  SectorMark,
  { cls: string; sym: string; key: "sectorPurple" | "sectorGreen" | "sectorYellow" | "sectorNone" }
> = {
  purple: { cls: "bg-sector-purple text-foreground", sym: "◆", key: "sectorPurple" },
  green: { cls: "bg-sector-green text-background", sym: "▲", key: "sectorGreen" },
  yellow: { cls: "bg-sector-yellow text-background", sym: "●", key: "sectorYellow" },
  none: { cls: "bg-muted text-muted-foreground", sym: "–", key: "sectorNone" },
};
/** Sector colours always carry a symbol, never colour alone. */
export function SectorBar({ marks }: { marks: SectorMark[] }) {
  const { t } = useLanguage();
  return (
    <span
      dir="ltr"
      className="inline-flex gap-0.5"
      role="img"
      aria-label={marks.map((m, i) => `S${i + 1} ${t(sectorStyle[m].key)}`).join(", ")}
    >
      {marks.map((m, i) => (
        <span
          key={i}
          className={cn(
            "flex h-4 w-6 items-center justify-center text-[9px] leading-none",
            sectorStyle[m].cls,
          )}
          aria-hidden
        >
          {sectorStyle[m].sym}
        </span>
      ))}
    </span>
  );
}

export function PositionDelta({ delta }: { delta: number | null }) {
  const { t } = useLanguage();
  if (delta === null) return <span className="w-6" aria-hidden />;
  const up = delta > 0,
    down = delta < 0;
  return (
    <span
      dir="ltr"
      className={cn(
        "inline-flex w-6 items-center justify-center font-mono text-[11px] font-bold tabular-nums",
        up ? "text-primary" : down ? "text-destructive" : "text-muted-foreground",
      )}
      aria-label={
        up
          ? `${t("positionUp")} ${delta}`
          : down
            ? `${t("positionDown")} ${-delta}`
            : t("positionSame")
      }
    >
      {up ? `▲${delta}` : down ? `▼${-delta}` : "–"}
    </span>
  );
}

export function StatTile({
  label,
  value,
  accent = false,
}: {
  label: string;
  value: ReactNode;
  accent?: boolean;
}) {
  return (
    <div className="min-w-0">
      <div className="text-[12px] font-medium text-muted-foreground">{label}</div>
      <div
        dir="ltr"
        className={cn(
          "mt-0.5 text-start text-[27px] font-extrabold italic leading-tight tabular-nums",
          accent && "text-primary text-glow-volt",
        )}
      >
        {value}
      </div>
    </div>
  );
}

export function TimingRow({
  position,
  number,
  callsign,
  country,
  gap,
  last,
  sectors,
  delta = null,
  fastest = false,
  pinned = false,
  me = false,
  onPin,
  statusLabel,
}: {
  position: number;
  /** DSQ / DNF / DNS / NC shown in place of a position. */
  statusLabel?: string;
  number: number | null;
  callsign: string;
  country?: string | null;
  gap: string;
  last?: string;
  sectors?: SectorMark[];
  delta?: number | null;
  fastest?: boolean;
  pinned?: boolean;
  me?: boolean;
  onPin?: () => void;
}) {
  const { t } = useLanguage();
  return (
    <li
      dir="ltr"
      className={cn(
        "snappy grid min-h-11 grid-cols-[26px_24px_auto_minmax(0,1fr)_auto_44px] items-center gap-1.5 border-b border-border/60 ps-2 text-sm",
        "rounded-[13px]",
        (pinned || me) && "bg-secondary/10",
      )}
    >
      {statusLabel ? (
        <span className="font-mono text-[11px] font-bold text-muted-foreground">{statusLabel}</span>
      ) : (
        <span
          className={cn(
            "font-display text-base font-black tabular-nums",
            position === 1 && "text-primary",
          )}
        >
          {position}
        </span>
      )}
      <PositionDelta delta={delta} />
      <NumberPlate n={number} size="sm" tone={me ? "primary" : "default"} />
      <span className="flex min-w-0 items-center gap-1.5">
        <span
          translate="no"
          className={cn("truncate font-mono font-bold", pinned && "text-secondary")}
        >
          {callsign}
        </span>
        <FlagBadge country={country} />
        {fastest && <FastestLapFlag />}
      </span>
      <span className="flex flex-col items-end font-mono tabular-nums leading-tight">
        <span className="text-[13px] font-bold">{gap}</span>
        {last && <span className="text-[11px] text-muted-foreground">{last}</span>}
        {sectors && <SectorBar marks={sectors} />}
      </span>
      {onPin ? (
        <button
          type="button"
          onClick={onPin}
          aria-pressed={pinned}
          aria-label={`${pinned ? t("unpin") : t("pin")} ${callsign}`}
          className="flex h-11 w-11 items-center justify-center"
        >
          <Star
            className={cn(
              "h-4 w-4 snappy",
              pinned ? "fill-secondary text-secondary" : "text-muted-foreground",
            )}
          />
        </button>
      ) : (
        <span />
      )}
    </li>
  );
}

/** Five-light start sequence. Lights come on one per second, then all go out = GO. */
export function StartLights({
  onGo,
  autoStart = false,
  showButton = true,
  stepMs = null,
  size = "sm",
  onLight,
}: {
  onGo?: () => void;
  autoStart?: boolean;
  /** Hide the preview control when the rig is part of a live start sequence. */
  showButton?: boolean;
  /** Override the per-light interval; defaults to 1s, or 300ms with reduced motion. */
  stepMs?: number | null;
  size?: "sm" | "lg";
  onLight?: (n: number) => void;
}) {
  const { t } = useLanguage();
  const [lit, setLit] = useState(0);
  const [out, setOut] = useState(false);
  const timers = useRef<ReturnType<typeof setTimeout>[]>([]);
  // Keep the latest callbacks: the sequence is started once, on mount.
  const go = useRef(onGo);
  const light = useRef(onLight);
  go.current = onGo;
  light.current = onLight;
  const run = () => {
    timers.current.forEach(clearTimeout);
    setOut(false);
    setLit(0);
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const step = stepMs ?? (reduced ? 300 : 1000);
    timers.current = [1, 2, 3, 4, 5].map((n) =>
      setTimeout(() => {
        setLit(n);
        light.current?.(n);
      }, n * step),
    );
    timers.current.push(
      setTimeout(
        () => {
          setOut(true);
          setLit(0);
          go.current?.();
        },
        5 * step + (reduced ? 200 : 400 + Math.random() * 600),
      ),
    );
  };
  useEffect(() => {
    if (autoStart) run();
    return () => timers.current.forEach(clearTimeout);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const bulb = size === "lg" ? "h-7 w-7" : "h-4 w-4";
  return (
    <div className="flex items-center gap-3">
      <div
        dir="ltr"
        className={cn("flex bg-carbon chamfer-sm", size === "lg" ? "gap-2.5 p-3" : "gap-1.5 p-2")}
        role="img"
        aria-label={out ? t("lightsOut") : `${lit}/5`}
      >
        {[1, 2, 3, 4, 5].map((n) => (
          <span
            key={n}
            className={cn(
              "flex flex-col bg-background",
              size === "lg" ? "gap-2 p-1.5" : "gap-1 p-1",
            )}
          >
            {[0, 1].map((r) => (
              <span
                key={r}
                className={cn(
                  "rounded-full",
                  bulb,
                  n <= lit
                    ? "light-on bg-destructive shadow-[0_0_10px_var(--destructive)]"
                    : "bg-muted",
                )}
              />
            ))}
          </span>
        ))}
      </div>
      {showButton && (
        <button
          type="button"
          onClick={run}
          className="min-h-11 px-2 font-mono text-[11px] font-bold uppercase tracking-[0.1em] text-secondary underline-offset-4 hover:underline"
        >
          {out ? t("lightsOut") : t("lightsPreview")}
        </button>
      )}
    </div>
  );
}

/** Driver-chosen favourites, kept on this device only. */
export function useFavourites() {
  const [ids, setIds] = useState<string[]>([]);
  useEffect(() => {
    try {
      const raw = localStorage.getItem("vexar.favourites");
      if (raw) setIds(JSON.parse(raw) as string[]);
    } catch {
      /* ignore */
    }
  }, []);
  const toggle = (id: string) =>
    setIds((cur) => {
      const next = cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id];
      localStorage.setItem("vexar.favourites", JSON.stringify(next));
      return next;
    });
  return { ids, toggle, has: (id: string) => ids.includes(id) };
}

/** Decorative, generic circuit outline (not a real track). */
export function TrackGlyph({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 120 70" className={cn("text-secondary", className)} aria-hidden>
      <path
        d="M14 50 C10 30 22 12 44 14 L70 18 C84 20 82 34 94 34 C108 34 112 50 100 58 L40 60 C26 61 16 58 14 50Z"
        fill="none"
        stroke="var(--border)"
        strokeWidth="7"
        strokeLinejoin="round"
      />
      <path
        d="M14 50 C10 30 22 12 44 14 L70 18 C84 20 82 34 94 34 C108 34 112 50 100 58 L40 60 C26 61 16 58 14 50Z"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <rect x="36" y="56" width="3" height="8" fill="var(--primary)" />
    </svg>
  );
}

export function SectionHead({ title, extra }: { title: string; extra?: ReactNode }) {
  return (
    <div className="mb-2 mt-6 flex min-h-11 items-center justify-between gap-3">
      <h2 className="text-[21px] font-extrabold">{title}</h2>
      {extra}
    </div>
  );
}
