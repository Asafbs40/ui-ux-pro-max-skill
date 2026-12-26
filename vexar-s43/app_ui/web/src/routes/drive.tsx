import { createFileRoute } from "@tanstack/react-router";
import { pageHead } from "@/lib/metadata";
// Drawn by RaceApp in __root.tsx (see RACE_APP_ROUTES).
export const Route = createFileRoute("/drive")({
  validateSearch: (search: Record<string, unknown>): { raceId?: string } =>
    typeof search["raceId"] === "string" ? { raceId: search["raceId"] } : {},
  head: () => pageHead("drive"),
  component: () => null,
});
