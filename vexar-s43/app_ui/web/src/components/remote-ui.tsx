import { useEffect, useState, type ReactNode } from "react";
import { Link, useRouter } from "@tanstack/react-router";
import { ArrowRight, ChevronRight, RefreshCw, Unplug, Flag, X, Menu } from "lucide-react";
import * as Dialog from "@radix-ui/react-dialog";
import { Button } from "@/components/ui/button";
import { useLanguage } from "./language-provider";
import { useQueryClient } from "@tanstack/react-query";
import type { TextKey } from "@/lib/dictionary";
import type { DataState } from "@/lib/racing-types";

export function Screen({
  title,
  eyebrow,
  children,
}: {
  title: TextKey;
  eyebrow?: TextKey;
  children: ReactNode;
}) {
  const { t } = useLanguage();
  return (
    <main className="px-[22px] pb-6 pt-3">
      <header className="mb-5">
        {eyebrow && (
          <div className="mb-1 text-[13px] font-semibold text-muted-foreground">{t(eyebrow)}</div>
        )}
        <h1 className="text-[40px] font-extrabold leading-[1.02] tracking-[-0.02em] rtl:tracking-normal">
          {t(title)}
        </h1>
      </header>
      {children}
    </main>
  );
}
export function RouteLink({
  to,
  children,
  primary = false,
}: {
  to:
    | "/"
    | "/race"
    | "/locations"
    | "/results"
    | "/prizes"
    | "/profile"
    | "/auth"
    | "/control"
    | "/shop";
  children: ReactNode;
  primary?: boolean;
}) {
  return (
    <Button
      asChild
      variant={primary ? "default" : "outline"}
      className="min-h-[50px] max-w-full px-5"
    >
      <Link to={to}>
        {children}
        <ArrowRight className="direction-icon" />
      </Link>
    </Button>
  );
}
export function StatePanel({
  title,
  hint,
  action,
  disconnected = false,
}: {
  title: TextKey;
  hint?: TextKey;
  action?: ReactNode;
  disconnected?: boolean;
}) {
  const { t } = useLanguage();
  return (
    <section className="rounded-xl bg-card p-6">
      <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-md bg-muted text-foreground">
        {disconnected ? <Unplug size={24} /> : <Flag size={24} />}
      </div>
      <h2 className="text-[21px] font-extrabold leading-snug">{t(title)}</h2>
      {hint && <p className="mt-2 text-sm text-muted-foreground">{t(hint)}</p>}
      {action && <div className="mt-6 flex flex-wrap gap-2">{action}</div>}
    </section>
  );
}
export function ServiceState({ account = false }: { account?: boolean }) {
  const { t } = useLanguage();
  const router = useRouter();
  const queryClient = useQueryClient();
  const [busy, setBusy] = useState(false);
  async function retry() {
    setBusy(true);
    await queryClient.invalidateQueries({ queryKey: ["racing"] });
    await router.invalidate();
    setBusy(false);
  }
  return (
    <StatePanel
      disconnected
      title={account ? "accountUnavailable" : "unavailable"}
      hint="errorHint"
      action={
        <>
          <Button variant="outline" className="min-h-11" onClick={retry} disabled={busy}>
            <RefreshCw className={busy ? "animate-spin" : ""} />
            {t(busy ? "loading" : "retry")}
          </Button>
          <RouteLink to="/">{t("home")}</RouteLink>
        </>
      }
    />
  );
}
export function DataBoundary({
  state,
  children,
}: {
  state: DataState;
  children: (data: Extract<DataState, { status: "ready" }>["data"]) => ReactNode;
}) {
  const { t } = useLanguage();
  if (state.status === "loading")
    return (
      <div role="status" className="space-y-3 py-5">
        <span className="text-sm text-muted-foreground">{t("loading")}</span>
        {[1, 2, 3].map((n) => (
          <div key={n} className="h-20 animate-pulse rounded-md bg-muted" />
        ))}
      </div>
    );
  if (state.status === "error" || state.status === "disconnected") return <ServiceState />;
  return <>{children(state.data)}</>;
}
export function InfoSheet({
  title,
  summary,
  children,
  compact = false,
  trigger,
}: {
  title: TextKey;
  summary: TextKey;
  children: ReactNode;
  compact?: boolean;
  trigger?: ReactNode;
}) {
  const { t, language } = useLanguage();
  return (
    <Dialog.Root>
      <Dialog.Trigger asChild>
        <Button
          variant="ghost"
          aria-label={t(title)}
          className={
            compact
              ? "h-11 w-11 p-0"
              : "min-h-16 w-full justify-between border-y border-border px-0 text-start"
          }
        >
          {compact ? (
            (trigger ?? <Menu />)
          ) : (
            <>
              <span className="min-w-0 whitespace-normal">
                <span className="block font-bold">{t(title)}</span>
                <span className="block text-xs text-muted-foreground">{t(summary)}</span>
              </span>
              <ChevronRight className="direction-icon" />
            </>
          )}
        </Button>
      </Dialog.Trigger>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-carbon/80" />
        <Dialog.Content
          dir={language === "he" ? "rtl" : "ltr"}
          className="info-sheet fixed inset-x-0 bottom-0 z-50 mx-auto max-h-[80dvh] max-w-[520px] overflow-y-auto rounded-t-[28px] bg-card p-6"
        >
          <Dialog.Title className="pe-12 text-[26px] font-extrabold italic">
            {t(title)}
          </Dialog.Title>
          <Dialog.Description asChild>
            <div className="mt-5 text-sm leading-relaxed text-muted-foreground">{children}</div>
          </Dialog.Description>
          <Dialog.Close asChild>
            <Button
              variant="ghost"
              size="icon"
              className="absolute end-3 top-3 min-h-11 min-w-11"
              aria-label={t("close")}
            >
              <X />
            </Button>
          </Dialog.Close>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
export function LocalDate({ value }: { value: string }) {
  const { language } = useLanguage();
  const [text, setText] = useState("—");
  useEffect(() => {
    setText(
      new Intl.DateTimeFormat(language === "he" ? "he-IL" : "en-GB", {
        dateStyle: "medium",
        timeStyle: "short",
        timeZoneName: undefined,
      }).format(new Date(value)),
    );
  }, [value, language]);
  return (
    <time dateTime={value} dir="ltr" className="font-mono tabular-nums text-sm">
      {text}
    </time>
  );
}
export function Countdown({ value }: { value: string }) {
  const { t } = useLanguage();
  const [remaining, setRemaining] = useState<number | null>(null);
  useEffect(() => {
    const tick = () => setRemaining(Math.max(0, new Date(value).getTime() - Date.now()));
    tick();
    const timer = setInterval(tick, 1000);
    return () => clearInterval(timer);
  }, [value]);
  if (remaining === null) return <span className="font-mono">—</span>;
  const cells = [
    [Math.floor(remaining / 86400000), "days"],
    [Math.floor(remaining / 3600000) % 24, "hours"],
    [Math.floor(remaining / 60000) % 60, "minutes"],
    [Math.floor(remaining / 1000) % 60, "seconds"],
  ] as const;
  return (
    <div className="grid grid-cols-4 gap-2" aria-label={t("countdown")}>
      {cells.map(([n, key]) => (
        <div key={key} className="min-w-0 border-t border-border py-3">
          <div dir="ltr" className="font-mono text-2xl font-bold tabular-nums">
            {String(n).padStart(2, "0")}
          </div>
          <div className="text-[11px] text-muted-foreground">{t(key)}</div>
        </div>
      ))}
    </div>
  );
}
