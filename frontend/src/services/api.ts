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
  incidenceDiagnostics: (category = "") => getJson<CountPoint[]>(`/analytics/incidence/diagnostics${category ? `?category=${encodeURIComponent(category)}` : ""}`),
  incidenceProcedures: (category = "") => getJson<CountPoint[]>(`/analytics/incidence/procedures${category ? `?category=${encodeURIComponent(category)}` : ""}`),
  incidenceTemporal: () => getJson<CountPoint[]>("/analytics/incidence/temporal"),
  incidenceGeographic: (uf = "", municipality = "") => {
    const params = new URLSearchParams();
    if (uf) params.set("uf", uf);
    if (municipality) params.set("municipality", municipality);
    const query = params.toString();
    return getJson<CountPoint[]>(`/analytics/incidence/geographic${query ? `?${query}` : ""}`);
  },
  incidenceDemographics: () => getJson<Record<string, CountPoint[]>>("/analytics/incidence/demographics"),
  ageDistribution: () => getJson<CountPoint[]>("/analytics/age-distribution"),
  genderDistribution: () => getJson<CountPoint[]>("/analytics/gender-distribution"),
  procedures: (category = "") => getJson<CountPoint[]>(`/analytics/procedures${category ? `?category=${encodeURIComponent(category)}` : ""}`),
  diagnostics: (category = "") => getJson<CountPoint[]>(`/analytics/diagnostics${category ? `?category=${encodeURIComponent(category)}` : ""}`),
  geography: (uf = "", municipality = "") => {
    const params = new URLSearchParams();
    if (uf) params.set("uf", uf);
    if (municipality) params.set("municipality", municipality);
    const query = params.toString();
    return getJson<CountPoint[]>(`/analytics/geography${query ? `?${query}` : ""}`);
  },
  temporalEvolution: () => getJson<CountPoint[]>("/analytics/temporal-evolution"),
  syntheticVsPublic: () => getJson<SyntheticVsPublic[]>("/analytics/synthetic-vs-public?limit=40"),
  associationRules: () => getJson<Paged<Rule>>("/analytics/association-rules?page=1&page_size=50"),
  quality: () => getJson<Record<string, unknown>[]>("/analytics/quality?limit=100"),
  dataQuality: () => getJson<Record<string, unknown>>("/analytics/data-quality"),
  integrity: () => getJson<Record<string, number>>("/analytics/integrity"),
  tableRelevance: () => getJson<Record<string, unknown>[]>("/analytics/table-relevance?limit=30")
};
