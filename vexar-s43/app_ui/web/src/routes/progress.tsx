import { createFileRoute } from "@tanstack/react-router";
import { pageHead } from "@/lib/metadata";
// Drawn by RaceApp in __root.tsx (see RACE_APP_ROUTES).
export const Route = createFileRoute("/progress")({
  head: () => pageHead("progress"),
  component: () => null,
});
