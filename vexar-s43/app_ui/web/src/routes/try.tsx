import { createFileRoute } from "@tanstack/react-router";
import { pageHead } from "@/lib/metadata";
// Drawn by RaceApp in __root.tsx (see RACE_APP_ROUTES).
export const Route = createFileRoute("/try")({
  head: () => pageHead("trial"),
  component: () => null,
});
