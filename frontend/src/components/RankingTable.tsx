type RankingTableProps = {
  title: string;
  rows: Array<Record<string, unknown>>;
};

export function RankingTable({ title, rows }: RankingTableProps) {
  return (
    <section className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <h2 className="mb-3 text-sm font-semibold text-slate-700">{title}</h2>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="border-b text-xs uppercase text-slate-500">
            <tr>
              <th className="py-2">Item</th>
              <th className="py-2">Contagem</th>
              <th className="py-2">%</th>
              <th className="py-2">Taxa/1000</th>
            </tr>
          </thead>
          <tbody>
            {rows.length ? rows.slice(0, 15).map((row, index) => (
              <tr key={`${row.label}-${index}`} className="border-b last:border-0">
                <td className="py-2">{String(row.label ?? row.range ?? row.period ?? "-")}</td>
                <td className="py-2">{String(row.count ?? 0)}</td>
                <td className="py-2">{Number(row.percentage ?? 0).toFixed(2)}</td>
                <td className="py-2">{Number(row.rate_per_1000 ?? 0).toFixed(2)}</td>
              </tr>
            )) : (
              <tr><td className="py-3 text-slate-500" colSpan={4}>Sem dados para os filtros atuais.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
