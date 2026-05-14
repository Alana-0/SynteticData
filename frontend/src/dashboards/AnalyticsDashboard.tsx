import { Activity, Database, FlaskConical, Network } from "lucide-react";
import { useCallback, useState } from "react";

import { BarChartCard } from "../charts/BarChartCard";
import { LineChartCard } from "../charts/LineChartCard";
import { AssociationRulesTable } from "../components/AssociationRulesTable";
import { Card } from "../components/Card";
import { FiltersPanel } from "../components/FiltersPanel";
import { RankingTable } from "../components/RankingTable";
import { SummaryCards } from "../components/SummaryCards";
import { useAnalytics } from "../hooks/useAnalytics";
import { analyticsApi } from "../services/api";
import type { CountPoint, Paged, Rule, Summary, SyntheticVsPublic } from "../types/analytics";

const emptySummary: Summary = {
  schemas: 0,
  tables_analyzed: 0,
  columns_analyzed: 0,
  synthetic_tables: 0,
  synthetic_rows: 0,
  tables_validated: 0,
  numeric_metrics: 0,
  mining_transactions: 0,
  association_rules: 0,
  public_states: 0,
  public_municipalities: 0,
  quality_score: 0,
  referential_integrity_issues: 0
};

function number(value: number) {
  return new Intl.NumberFormat("pt-BR").format(value);
}

export function AnalyticsDashboard() {
  const [uf, setUf] = useState("");
  const [municipality, setMunicipality] = useState("");
  const [category, setCategory] = useState("");

  const summary = useAnalytics(analyticsApi.summary, emptySummary);
  const age = useAnalytics<CountPoint[]>(analyticsApi.ageDistribution, []);
  const gender = useAnalytics<CountPoint[]>(analyticsApi.genderDistribution, []);
  const temporal = useAnalytics<CountPoint[]>(analyticsApi.incidenceTemporal, []);
  const comparison = useAnalytics<SyntheticVsPublic[]>(analyticsApi.syntheticVsPublic, []);
  const rules = useAnalytics<Paged<Rule>>(analyticsApi.associationRules, { items: [], page: 1, page_size: 50, total: 0 });

  const loadDiagnostics = useCallback(() => analyticsApi.incidenceDiagnostics(category), [category]);
  const loadProcedures = useCallback(() => analyticsApi.incidenceProcedures(category), [category]);
  const loadGeographic = useCallback(() => analyticsApi.incidenceGeographic(uf, municipality), [uf, municipality]);
  const diagnostics = useAnalytics<CountPoint[]>(loadDiagnostics, []);
  const procedures = useAnalytics<CountPoint[]>(loadProcedures, []);
  const geography = useAnalytics<CountPoint[]>(loadGeographic, []);

  const hasError = summary.error ?? age.error ?? gender.error;
  const summaryCards = [
    { label: "Pacientes/registros sintéticos", value: number(summary.data.synthetic_rows) },
    { label: "Tabelas analisadas", value: number(summary.data.tables_analyzed) },
    { label: "Procedimentos", value: number(procedures.data.reduce((acc, item) => acc + item.count, 0)) },
    { label: "Diagnósticos", value: number(diagnostics.data.reduce((acc, item) => acc + item.count, 0)) },
    { label: "Municípios IBGE", value: number(summary.data.public_municipalities) },
    { label: "Períodos temporais", value: number(temporal.data.length) },
    { label: "Score qualidade", value: `${summary.data.quality_score || 0}%` },
    { label: "Problemas FK", value: number(summary.data.referential_integrity_issues) }
  ];

  return (
    <main className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
          <div>
            <h1 className="text-xl font-semibold text-slate-950">Dados Sintéticos Hospitalares</h1>
            <p className="mt-1 text-sm text-slate-600">Incidência, frequência, distribuição, comparação e mineração de padrões</p>
          </div>
          <div className="rounded-md bg-emerald-50 px-3 py-2 text-sm font-medium text-emerald-800">LGPD safe</div>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-6 py-6">
        {hasError ? (
          <Card>
            <div className="text-sm text-red-700">API indisponível. Execute python main.py start-api antes do dashboard.</div>
          </Card>
        ) : null}

        <SummaryCards items={summaryCards} />

        <Card title="Filtros globais" className="mt-6">
          <FiltersPanel
            uf={uf}
            municipality={municipality}
            category={category}
            onUfChange={setUf}
            onMunicipalityChange={setMunicipality}
            onCategoryChange={setCategory}
          />
        </Card>

        <section className="mt-6 grid gap-4 lg:grid-cols-2">
          <BarChartCard title="Distribuição por faixa etária" data={age.data} labelKey="range" valueKey="count" />
          <BarChartCard title="Distribuição por sexo" data={gender.data} labelKey="label" valueKey="count" />
          <LineChartCard title="Incidência temporal" data={temporal.data} labelKey="period" valueKey="count" />
          <BarChartCard title="Incidência geográfica" data={geography.data} labelKey="label" valueKey="count" />
          <BarChartCard title="Ranking de diagnósticos" data={diagnostics.data} labelKey="label" valueKey="count" />
          <BarChartCard title="Ranking de procedimentos" data={procedures.data} labelKey="label" valueKey="count" />
        </section>

        <section className="mt-6 grid gap-4 lg:grid-cols-2">
          <RankingTable title="Incidência de diagnósticos" rows={diagnostics.data} />
          <RankingTable title="Incidência de procedimentos" rows={procedures.data} />
          <RankingTable title="Incidência geográfica" rows={geography.data} />
          <RankingTable title="Comparação sintético x público" rows={comparison.data.map((row) => ({
            label: row.table_name,
            count: row.synthetic_count,
            percentage: row.percentage_difference ?? 0,
            rate_per_1000: row.real_count
          }))} />
        </section>

        <section className="mt-6 grid gap-4 lg:grid-cols-3">
          <Card>
            <div className="flex items-center gap-3">
              <Database className="h-5 w-5 text-clinic" />
              <div>
                <div className="text-sm font-semibold">ETL e PostgreSQL</div>
                <div className="text-sm text-slate-600">Dados públicos agregados e dados sintéticos em schemas separados.</div>
              </div>
            </div>
          </Card>
          <Card>
            <div className="flex items-center gap-3">
              <FlaskConical className="h-5 w-5 text-signal" />
              <div>
                <div className="text-sm font-semibold">Qualidade sintética</div>
                <div className="text-sm text-slate-600">{number(summary.data.numeric_metrics)} métricas estatísticas geradas.</div>
              </div>
            </div>
          </Card>
          <Card>
            <div className="flex items-center gap-3">
              <Network className="h-5 w-5 text-amber" />
              <div>
                <div className="text-sm font-semibold">Mineração</div>
                <div className="text-sm text-slate-600">{number(summary.data.mining_transactions)} transações sintéticas processadas.</div>
              </div>
            </div>
          </Card>
        </section>

        <Card title="Mineração de padrões" className="mt-6">
          <AssociationRulesTable rules={rules.data.items} />
        </Card>

        {summary.loading ? (
          <div className="mt-4 flex items-center gap-2 text-sm text-slate-500">
            <Activity className="h-4 w-4 animate-pulse" />
            Atualizando métricas
          </div>
        ) : null}
      </div>
    </main>
  );
}
