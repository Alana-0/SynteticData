type FiltersPanelProps = {
  uf: string;
  municipality: string;
  category: string;
  onUfChange: (value: string) => void;
  onMunicipalityChange: (value: string) => void;
  onCategoryChange: (value: string) => void;
};

export function FiltersPanel({
  uf,
  municipality,
  category,
  onUfChange,
  onMunicipalityChange,
  onCategoryChange
}: FiltersPanelProps) {
  return (
    <div className="grid gap-3 md:grid-cols-3">
      <input className="rounded-md border border-slate-300 px-3 py-2 text-sm" placeholder="UF, exemplo: MG" value={uf} onChange={(event) => onUfChange(event.target.value)} />
      <input className="rounded-md border border-slate-300 px-3 py-2 text-sm" placeholder="Municipio" value={municipality} onChange={(event) => onMunicipalityChange(event.target.value)} />
      <input className="rounded-md border border-slate-300 px-3 py-2 text-sm" placeholder="Diagnostico/procedimento" value={category} onChange={(event) => onCategoryChange(event.target.value)} />
    </div>
  );
}
