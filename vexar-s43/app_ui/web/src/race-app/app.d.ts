/** What the account really holds. Every field is optional: without it the app shows an honest empty state. */
export type RaceAppData = {
  signedIn: boolean;
  staff: boolean;
  name?: string;
  num?: string;
  /** The driver's own next race. No race, no countdown. */
  next?: { id: string; name: string; at: number; pos?: number };
  races: { id: string; name: string; when: string }[];
  /** Season standings of published results: car number, name (he), name (en), points, 1 = this driver. */
  table?: [string, string, string, number, 0 | 1][];
};
export type RaceAppPage = "home" | "race" | "rank" | "me" | "drive";
export type RaceApp = {
  attach(at: HTMLElement, page?: string): void;
  detach(): void;
  show(page: string): void;
  set(data: RaceAppData): void;
  lang(language: "en" | "he"): void;
};
export function create(options: {
  lap: unknown;
  vis: unknown;
  img: Record<"low" | "live" | "win" | "logo", string>;
  load: () => Promise<{ meta: unknown; bytes: ArrayBuffer }>;
  data?: RaceAppData;
  lang?: "en" | "he";
  onLang?: (language: "en" | "he") => void;
  onPage?: (page: RaceAppPage) => void;
  nav?: (path: string) => void;
}): RaceApp;
