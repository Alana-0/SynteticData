import { MetricCard } from "./MetricCard";

type SummaryCardsProps = {
  items: Array<{ label: string; value: number | string }>;
};

export function SummaryCards({ items }: SummaryCardsProps) {
  return (
    <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      {items.map((item) => (
        <MetricCard key={item.label} label={item.label} value={item.value} />
      ))}
    </section>
  );
}
