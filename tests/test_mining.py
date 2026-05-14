from pathlib import Path

import pandas as pd

from src.mining.patterns import mine_patterns


def test_mine_patterns_handles_empty_itemsets(tmp_path: Path) -> None:
    synthetic_dir = tmp_path / "synthetic"
    output_dir = tmp_path / "mining"
    synthetic_dir.mkdir()
    pd.DataFrame(
        {
            "categoria_a": [f"a_{index}" for index in range(50)],
            "categoria_b": [f"b_{index}" for index in range(50)],
        }
    ).to_csv(synthetic_dir / "eventos.csv", index=False)

    report = mine_patterns(
        synthetic_dir=synthetic_dir,
        output_dir=output_dir,
        min_support=0.5,
    )

    assert report["itemsets"] == 0
    assert (output_dir / "association_rules.csv").exists()
