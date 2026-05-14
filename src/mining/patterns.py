from __future__ import annotations

from pathlib import Path

import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules, fpgrowth
from mlxtend.preprocessing import TransactionEncoder

from src.utils.io import ensure_dir, write_json
from src.utils.logging import get_logger


LOGGER = get_logger(__name__)


def _row_to_transaction(row: pd.Series) -> list[str]:
    items = []
    for column, value in row.items():
        if pd.isna(value):
            continue
        text = str(value)
        if len(text) > 40:
            text = text[:40]
        items.append(f"{column}={text}")
    return items


def _load_transactions(synthetic_dir: Path, max_rows_per_table: int = 1000) -> list[list[str]]:
    transactions: list[list[str]] = []
    for csv_path in synthetic_dir.glob("*.csv"):
        if csv_path.name == "manifest.csv":
            continue
        frame = pd.read_csv(csv_path, nrows=max_rows_per_table)
        candidate_cols = [
            col
            for col in frame.columns
            if 1 < frame[col].nunique(dropna=True) <= 15
            and not pd.api.types.is_float_dtype(frame[col])
            and not pd.api.types.is_integer_dtype(frame[col])
        ][:8]
        if not candidate_cols:
            continue
        for _, row in frame[candidate_cols].iterrows():
            transaction = _row_to_transaction(row)
            if len(transaction) >= 2:
                transactions.append(transaction)
    return transactions


def _write_empty_outputs(output_dir: Path, report: dict, summary: str) -> dict:
    pd.DataFrame(columns=["support", "itemsets"]).to_csv(
        output_dir / "frequent_itemsets_apriori.csv", index=False
    )
    pd.DataFrame(columns=["support", "itemsets"]).to_csv(
        output_dir / "frequent_itemsets_fpgrowth.csv", index=False
    )
    pd.DataFrame(columns=["antecedents", "consequents", "support", "confidence", "lift"]).to_csv(
        output_dir / "association_rules.csv", index=False
    )
    write_json(output_dir / "mining_report.json", report)
    with (output_dir / "mining_summary.md").open("w", encoding="utf-8") as file:
        file.write("# Resumo da Mineracao de Padroes\n\n")
        file.write(summary)
        file.write("\n")
    return report


def mine_patterns(
    synthetic_dir: Path,
    output_dir: Path,
    min_support: float = 0.05,
    min_confidence: float = 0.4,
    max_rows_per_table: int = 1000,
) -> dict:
    ensure_dir(output_dir)
    transactions = _load_transactions(synthetic_dir, max_rows_per_table=max_rows_per_table)
    if not transactions:
        report = {"transactions": 0, "itemsets": 0, "rules": 0}
        return _write_empty_outputs(
            output_dir,
            report,
            "Nenhuma transacao sintetica elegivel foi encontrada.",
        )

    encoder = TransactionEncoder()
    encoded = encoder.fit(transactions).transform(transactions)
    matrix = pd.DataFrame(encoded, columns=encoder.columns_)
    if matrix.shape[1] > 200:
        frequencies = matrix.sum(axis=0).sort_values(ascending=False).head(200)
        matrix = matrix[frequencies.index]

    supports = [min_support, 0.03, 0.02, 0.01]
    itemsets = pd.DataFrame()
    fp_itemsets = pd.DataFrame()
    support_used = min_support
    for support in supports:
        itemsets = apriori(matrix, min_support=support, use_colnames=True)
        fp_itemsets = fpgrowth(matrix, min_support=support, use_colnames=True)
        support_used = support
        if not itemsets.empty:
            break

    if itemsets.empty:
        report = {
            "transactions": len(transactions),
            "itemsets": 0,
            "fp_itemsets": 0,
            "rules": 0,
            "support_used": support_used,
            "note": "Nenhum itemset frequente encontrado nos dados sinteticos atuais.",
        }
        LOGGER.warning("Nenhum itemset frequente encontrado em %s transacoes.", len(transactions))
        return _write_empty_outputs(
            output_dir,
            report,
            "Nenhum itemset frequente foi encontrado nos dados sinteticos atuais.",
        )

    rules = association_rules(itemsets, metric="confidence", min_threshold=min_confidence)

    for frame in (itemsets, fp_itemsets):
        if "itemsets" in frame.columns:
            frame["itemsets"] = frame["itemsets"].apply(lambda values: "; ".join(sorted(values)))
    if not rules.empty:
        rules["antecedents"] = rules["antecedents"].apply(lambda values: "; ".join(sorted(values)))
        rules["consequents"] = rules["consequents"].apply(lambda values: "; ".join(sorted(values)))
        rules = rules.sort_values(["lift", "confidence", "support"], ascending=False)

    itemsets.to_csv(output_dir / "frequent_itemsets_apriori.csv", index=False)
    fp_itemsets.to_csv(output_dir / "frequent_itemsets_fpgrowth.csv", index=False)
    rules.to_csv(output_dir / "association_rules.csv", index=False)

    top_rules = rules.head(10).to_dict(orient="records") if not rules.empty else []
    report = {
        "transactions": len(transactions),
        "itemsets": int(len(itemsets)),
        "fp_itemsets": int(len(fp_itemsets)),
        "rules": int(len(rules)),
        "support_used": support_used,
        "top_rules": top_rules,
    }
    write_json(output_dir / "mining_report.json", report)
    with (output_dir / "mining_summary.md").open("w", encoding="utf-8") as file:
        file.write("# Resumo da Mineracao de Padroes\n\n")
        file.write(f"- Transacoes sinteticas: {len(transactions)}\n")
        file.write(f"- Itemsets frequentes Apriori: {len(itemsets)}\n")
        file.write(f"- Regras de associacao: {len(rules)}\n")
    LOGGER.info("Mineracao salva em %s", output_dir)
    return report
