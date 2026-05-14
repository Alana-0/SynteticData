import type { CountPoint, Paged, Rule, Summary, SyntheticVsPublic } from "../types/analytics";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_URL}${path}`);
  if (!response.ok) {
    throw new Error(`Falha ao consultar ${path}`);
  }
  return response.json() as Promise<T>;
}

export const analyticsApi = {
  summary: () => getJson<Summary>("/analytics/summary"),
  ageDistribution: () => getJson<CountPoint[]>("/analytics/age-distribution"),
  genderDistribution: () => getJson<CountPoint[]>("/analytics/gender-distribution"),
  procedures: () => getJson<CountPoint[]>("/analytics/procedures"),
  diagnostics: () => getJson<CountPoint[]>("/analytics/diagnostics"),
  geography: () => getJson<CountPoint[]>("/analytics/geography"),
  temporalEvolution: () => getJson<CountPoint[]>("/analytics/temporal-evolution"),
  syntheticVsPublic: () => getJson<SyntheticVsPublic[]>("/analytics/synthetic-vs-public?limit=40"),
  associationRules: () => getJson<Paged<Rule>>("/analytics/association-rules?page=1&page_size=50"),
  quality: () => getJson<Record<string, unknown>[]>("/analytics/quality?limit=100"),
  integrity: () => getJson<Record<string, number>>("/analytics/integrity"),
  tableRelevance: () => getJson<Record<string, unknown>[]>("/analytics/table-relevance?limit=30")
};
