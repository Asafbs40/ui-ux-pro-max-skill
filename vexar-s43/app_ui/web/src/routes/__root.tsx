import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  Outlet,
  Link,
  createRootRouteWithContext,
  useRouter,
  useRouterState,
  HeadContent,
  Scripts,
  type ErrorComponentProps,
} from "@tanstack/react-router";
import { useEffect, useState, type ReactNode } from "react";
import type { User } from "@supabase/supabase-js";
import { supabase } from "@/integrations/supabase/client";
import { DriverAuthProvider } from "@/components/driver-auth";
import { publicRacingQuery } from "@/lib/racing-queries";
import { catalogQuery } from "@/lib/catalog-queries";

import appCss from "../styles.css?url";
import { reportLovableError } from "../lib/lovable-error-reporting";
import { VexarNav } from "@/components/vexar-nav";
import { VexarFooter } from "@/components/vexar-footer";
import { BrandLogo } from "@/components/brand-logo";
import { LanguageProvider, useLanguage } from "@/components/language-provider";
import { RacingProvider } from "@/components/racing-provider";
import { RACE_APP_ROUTES, RaceApp } from "@/components/race-app";
import { Button } from "@/components/ui/button";
import { PWA_THEME_COLOR } from "@/lib/pwa-colors";
import { routeMetadata } from "@/lib/dictionary";

function NotFoundComponent() {
  const { t } = useLanguage();
  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <div className="flex max-w-md flex-col items-center text-center">
        <BrandLogo mark="emblem" className="mb-6 h-12" />
        <h1 className="text-7xl font-bold text-foreground">404</h1>
        <h2 className="mt-4 text-xl font-semibold text-foreground">{t("notFound")}</h2>
        <div className="mt-6">
          <Link
            to="/"
            className="inline-flex items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            {t("home")}
          </Link>
        </div>
      </div>
    </div>
  );
}

function ErrorComponent({ error, reset }: ErrorComponentProps) {
  const { t } = useLanguage();
  console.error(error);
  const router = useRouter();
  useEffect(() => {
    reportLovableError(error, { boundary: "tanstack_root_error_component" });
  }, [error]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <div className="max-w-md text-center">
        <h1 className="text-xl font-semibold tracking-tight text-foreground">{t("error")}</h1>
        <p className="mt-2 text-sm text-muted-foreground">{t("errorHint")}</p>
        <div className="mt-6 flex flex-wrap justify-center gap-2">
          <Button
            onClick={() => {
              router.invalidate();
              reset();
            }}
            className="inline-flex items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            {t("retry")}
          </Button>
          <a
            href="/"
            className="inline-flex items-center justify-center rounded-md border border-input bg-background px-4 py-2 text-sm font-medium text-foreground transition-colors hover:bg-accent"
          >
            {t("home")}
          </a>
        </div>
      </div>
    </div>
  );
}

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  loader: async ({ context }) => {
    await Promise.all([
      context.queryClient.ensureQueryData(publicRacingQuery),
      context.queryClient.ensureQueryData(catalogQuery),
    ]);
  },
  head: () => ({
    meta: [
      { charSet: "utf-8" },
      { name: "viewport", content: "width=device-width, initial-scale=1, viewport-fit=cover" },
      { name: "theme-color", content: PWA_THEME_COLOR },
      { name: "apple-mobile-web-app-capable", content: "yes" },
      { name: "apple-mobile-web-app-status-bar-style", content: "black-translucent" },
      { name: "apple-mobile-web-app-title", content: "VEXAR" },
      { title: routeMetadata.root[0] },
      {
        name: "description",
        content: routeMetadata.root[1],
      },
      { name: "author", content: "VEXAR" },
      { property: "og:title", content: routeMetadata.root[0] },
      {
        property: "og:description",
        content: routeMetadata.root[1],
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
    links: [
      { rel: "stylesheet", href: appCss },
      // ?v=2 forces phones to refetch the brand v2 home-screen icons.
      { rel: "manifest", href: "/manifest.webmanifest?v=2" },
      { rel: "apple-touch-icon", sizes: "180x180", href: "/icons/apple-touch-icon.png?v=2" },
      { rel: "icon", type: "image/png", sizes: "64x64", href: "/favicon.png?v=2" },
      { rel: "icon", type: "image/x-icon", sizes: "any", href: "/favicon.ico?v=2" },
    ],
  }),
  shellComponent: RootShell,
  component: RootComponent,
  notFoundComponent: NotFoundComponent,
  errorComponent: ErrorComponent,
});

function RootShell({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <head>
        <HeadContent />
      </head>
      <body>
        <LanguageProvider>{children}</LanguageProvider>
        <Scripts />
      </body>
    </html>
  );
}

function RootComponent() {
  const { queryClient } = Route.useRouteContext();
  const router = useRouter();
  const [driver, setDriver] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    let active = true;
    const sync = async () => {
      const { data, error } = await supabase.auth.getUser();
      if (!active) return;
      setDriver(error ? null : data.user);
      setReady(true);
    };
    void sync();
    const { data } = supabase.auth.onAuthStateChange((event) => {
      if (event !== "SIGNED_IN" && event !== "SIGNED_OUT" && event !== "USER_UPDATED") return;
      if (event === "SIGNED_OUT") {
        setDriver(null);
        setReady(true);
        void queryClient
          .cancelQueries({ queryKey: ["racing", "driver"] })
          .then(() => queryClient.removeQueries({ queryKey: ["racing", "driver"] }));
        void router.invalidate();
        return;
      }
      setReady(false);
      setTimeout(() => {
        if (active)
          void sync().then(() => {
            void router.invalidate();
            void queryClient.invalidateQueries({ queryKey: ["racing", "driver"] });
          });
      }, 0);
    });
    return () => {
      active = false;
      data.subscription.unsubscribe();
    };
  }, [queryClient, router]);
  const pathname = useRouterState({ select: (s) => s.location.pathname });

  return (
    <QueryClientProvider client={queryClient}>
      <DriverAuthProvider driver={driver} ready={ready}>
        {pathname in RACE_APP_ROUTES ? (
          <>
            <RaceApp path={pathname} />
            <Outlet />
          </>
        ) : (
          <RacingProvider>
            <div className="min-h-screen bg-background">
              <div className="remote-shell mx-auto min-h-screen w-full max-w-[520px]">
                <VexarNav />
                <div key={pathname} className="page-in">
                  <Outlet />
                </div>
                <VexarFooter />
              </div>
            </div>
          </RacingProvider>
        )}
      </DriverAuthProvider>
    </QueryClientProvider>
  );
}
