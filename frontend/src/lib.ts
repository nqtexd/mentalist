import { useQuery } from "@tanstack/react-query";
export const cats = [
  "name",
  "strength",
  "unit",
  "instructions",
  "expiry",
  "visibility",
  "counterfactual",
];
export const effects = [
  "font variation",
  "small text",
  "background variation",
  "rotation",
  "glare",
  "blur",
  "partial occlusion",
  "low contrast",
  "distracting text",
];
export const names: Record<string, string> = {
  name: "Name matching",
  strength: "Strength matching",
  unit: "Printed units",
  instructions: "Route & instructions",
  expiry: "Date & expiry",
  visibility: "Visibility & abstention",
  counterfactual: "Counterfactual pairs",
};
export const disclaimer =
  "Research benchmark only. Synthetic medication data. Not intended for clinical decision-making.";
export interface Dataset {
  id: string;
  name: string;
  count: number;
  seed: number;
  created: string;
  questions: number;
  categories: string[];
  difficulty: string;
  transforms: string[];
  validated: boolean;
}
export interface Case {
  id: string;
  local_id: string;
  dataset: string;
  seed: number;
  category: string;
  difficulty: string;
  expected: string;
  question: string;
  rationale: string;
  transforms: string[];
  pair: string | null;
  pair_kind: string | null;
  change: string | null;
  boxes: Record<string, number[]>;
  flagged: boolean;
}
export interface Model {
  provider: string;
  model: string;
  configured: boolean;
  credential: boolean;
  input: string;
}
export interface Metrics {
  high_confidence_false_matches: number;
  attempted: number;
  valid: number;
  invalid: number;
  errors: number;
  accuracy: number | null;
  false_match: number | null;
  false_mismatch: number | null;
  failure_to_abstain: number | null;
  abstention_accuracy: number | null;
  flip_accuracy: number | null;
  invariance: number | null;
  stable_pair_accuracy: number | null;
  latency: number | null;
  categories: Record<string, number>;
  distribution: Record<string, number>;
  transforms: Record<string, number>;
  confusion: Record<string, Record<string, number>>;
}
export interface Run {
  id: string;
  dataset: string;
  dataset_name: string;
  name: string;
  provider: string;
  model: string;
  created: string;
  finished: string | null;
  status: string;
  planned: string[];
  metrics: Metrics;
}
export interface Result {
  id: string;
  run: string;
  dataset: string;
  local_id: string;
  model: string;
  expected: string;
  answer: string | null;
  confidence: number | null;
  evidence: string | null;
  raw: string | null;
  error: string | null;
  outcome: string;
  latency: number;
  category: string;
  difficulty: string;
  transforms: string[];
}
export interface Health {
  status: string;
  database: boolean;
  directory: boolean;
  datasets: number;
  runs: number;
}
export async function api<T>(
  path: string,
  method = "GET",
  body?: unknown,
): Promise<T> {
  const r = await fetch("/api/" + path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) {
    const e = await r.json().catch(() => ({}));
    throw Error(
      typeof e.detail === "string"
        ? e.detail
        : "Request failed. Check your inputs and backend connection.",
    );
  }
  return r.json();
}
export function useApi<T>(path: string, poll = false) {
  return useQuery<T>({
    queryKey: [path],
    queryFn: () => api<T>(path),
    enabled: !!path,
    refetchInterval: poll ? 2500 : false,
    retry: false,
  });
}
export const pct = (v: number | null | undefined) =>
  v == null ? "—" : (100 * v).toFixed(1) + "%";
export const day = (s: string) => new Date(s).toLocaleString();
export const defaults = {
  count: 50,
  seed: 42,
  difficulty: "mixed",
  concurrency: 1,
  timeout: 45,
  retries: 0,
};
export function prefs(): typeof defaults {
  try {
    return {
      ...defaults,
      ...JSON.parse(localStorage.getItem("rxguard.preferences") || "{}"),
    };
  } catch {
    return defaults;
  }
}
