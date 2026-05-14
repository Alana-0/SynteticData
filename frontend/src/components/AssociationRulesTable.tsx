import type { Rule } from "../types/analytics";

type AssociationRulesTableProps = {
  rules: Rule[];
};

export function AssociationRulesTable({ rules }: AssociationRulesTableProps) {
  return (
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
          {rules.length ? rules.map((rule, index) => (
            <tr key={`${rule.antecedents}-${index}`} className="border-b last:border-0">
              <td className="max-w-xs py-2">{rule.antecedents}</td>
              <td className="max-w-xs py-2">{rule.consequents}</td>
              <td className="py-2">{rule.support?.toFixed(3)}</td>
              <td className="py-2">{rule.confidence?.toFixed(3)}</td>
              <td className="py-2">{rule.lift?.toFixed(3)}</td>
            </tr>
          )) : (
            <tr><td className="py-3 text-slate-500" colSpan={5}>Nenhuma regra acima dos limiares atuais.</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );
}
