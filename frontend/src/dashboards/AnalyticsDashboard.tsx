import { Activity, Database, FlaskConical, Network } from "lucide-react";

import { BarChartCard } from "../charts/BarChartCard";
import { Card } from "../components/Card";
import { MetricCard } from "../components/MetricCard";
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
  association_rules: 0
};

function number(value: number) {
  return new Intl.NumberFormat("pt-BR").format(value);
}

export function AnalyticsDashboard() {
  const summary = useAnalytics(analyticsApi.summary, emptySummary);
  const age = useAnalytics<CountPoint[]>(analyticsApi.ageDistribution, []);
  const gender = useAnalytics<CountPoint[]>(analyticsApi.genderDistribution, []);
  const procedures = useAnalytics<CountPoint[]>(analyticsApi.procedures, []);
  const diagnostics = useAnalytics<CountPoint[]>(analyticsApi.diagnostics, []);
  const temporal = useAnalytics<CountPoint[]>(analyticsApi.temporalEvolution, []);
  const comparison = useAnalytics<SyntheticVsPublic[]>(analyticsApi.syntheticVsPublic, []);
  const rules = useAnalytics<Paged<Rule>>(analyticsApi.associationRules, { items: [], page: 1, page_size: 50, total: 0 });

  const hasError = summary.error ?? age.error ?? gender.error;

  return (
    <main className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
          <div>
            <h1 className="text-xl font-semibold text-slate-950">Dados Sinteticos Hospitalares</h1>
            <p className="mt-1 text-sm text-slate-600">Dashboards analiticos locais com dados sinteticos e agregados seguros</p>
          </div>
          <div className="rounded-md bg-emerald-50 px-3 py-2 text-sm font-medium text-emerald-800">LGPD safe</div>
        </div>
      </header>

      <div className="mx-auto max-w-7xl px-6 py-6">
        {hasError ? (
          <Card>
            <div className="text-sm text-red-700">API indisponivel. Execute python main.py start-api antes do dashboard.</div>
          </Card>
        ) : null}

        <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <MetricCard label="Tabelas analisadas" value={number(summary.data.tables_analyzed)} />
          <MetricCard label="Colunas analisadas" value={number(summary.data.columns_analyzed)} />
          <MetricCard label="Registros sinteticos" value={number(summary.data.synthetic_rows)} />
          <MetricCard label="Regras mineradas" value={number(summary.data.association_rules)} />
        </section>

        <section className="mt-6 grid gap-4 lg:grid-cols-2">
          <BarChartCard title="Distribuicao de idade" data={age.data} labelKey="range" valueKey="count" />
          <BarChartCard title="Distribuicao de sexo" data={gender.data} labelKey="label" valueKey="count" />
          <BarChartCard title="Evolucao temporal" data={temporal.data} labelKey="period" valueKey="count" />
          <BarChartCard title="Procedimentos frequentes" data={procedures.data} labelKey="label" valueKey="count" />
          <BarChartCard title="Diagnosticos frequentes" data={diagnostics.data} labelKey="label" valueKey="count" />
          <BarChartCard title="Comparacao publico x sintetico" data={comparison.data} labelKey="table_name" valueKey="synthetic_count" />
        </section>

        <section className="mt-6 grid gap-4 lg:grid-cols-3">
          <Card>
            <div className="flex items-center gap-3">
              <Database className="h-5 w-5 text-clinic" />
              <div>
                <div className="text-sm font-semibold">ETL e PostgreSQL</div>
                <div className="text-sm text-slate-600">Arquitetura preparada para dados publicos agregados e dados sinteticos.</div>
              </div>
            </div>
          </Card>
          <Card>
            <div className="flex items-center gap-3">
              <FlaskConical className="h-5 w-5 text-signal" />
              <div>
                <div className="text-sm font-semibold">Qualidade sintetica</div>
                <div className="text-sm text-slate-600">{number(summary.data.numeric_metrics)} metricas estatisticas geradas.</div>
              </div>
            </div>
          </Card>
          <Card>
            <div className="flex items-center gap-3">
              <Network className="h-5 w-5 text-amber" />
              <div>
                <div className="text-sm font-semibold">Mineracao</div>
                <div className="text-sm text-slate-600">{number(summary.data.mining_transactions)} transacoes sinteticas processadas.</div>
              </div>
            </div>
          </Card>
        </section>

        <Card title="Regras de associacao" className="mt-6">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2">Antecedentes</th>
                  <th className="py-2">Consequentes</th>
                  <th className="py-2">Suporte</th>
                  <th className="py-2">Confianca</th>
                  <th className="py-2">Lift</th>
                </tr>
              </thead>
              <tbody>
                {rules.data.items.length ? (
                  rules.data.items.map((rule, index) => (
                    <tr key={`${rule.antecedents}-${index}`} className="border-b last:border-0">
                      <td className="max-w-xs py-2">{rule.antecedents}</td>
                      <td className="max-w-xs py-2">{rule.consequents}</td>
                      <td className="py-2">{rule.support?.toFixed(3)}</td>
                      <td className="py-2">{rule.confidence?.toFixed(3)}</td>
                      <td className="py-2">{rule.lift?.toFixed(3)}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td className="py-3 text-slate-500" colSpan={5}>
                      Nenhuma regra acima dos limiares atuais.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Card>

        {summary.loading ? (
          <div className="mt-4 flex items-center gap-2 text-sm text-slate-500">
            <Activity className="h-4 w-4 animate-pulse" />
            Atualizando metricas
          </div>
        ) : null}
      </div>
    </main>
  );
}
