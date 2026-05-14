from pathlib import Path

import pandas as pd

from src.config.settings import Settings
from src.synthetic.generator import generate_synthetic_data
from src.utils.io import write_json


def test_generate_synthetic_data_creates_csv(tmp_path: Path) -> None:
    metadata = {
        "tables": [
            {
                "table_name": "paciente",
                "row_count": 10,
                "primary_key": ["id"],
                "foreign_keys": [],
                "columns": [
                    {"column_name": "id", "data_type": "integer", "udt_name": "int4", "is_nullable": "NO"},
                    {"column_name": "idade", "data_type": "integer", "udt_name": "int4", "is_nullable": "YES"},
                    {"column_name": "sexo", "data_type": "text", "udt_name": "text", "is_nullable": "YES"},
                    {"column_name": "cpf", "data_type": "text", "udt_name": "text", "is_nullable": "YES"},
                ],
            }
        ]
    }
    metadata_path = tmp_path / "schema.json"
    output_dir = tmp_path / "synthetic"
    write_json(metadata_path, metadata)

    generate_synthetic_data(
        metadata_path=metadata_path,
        output_dir=output_dir,
        settings=Settings(default_rows_per_table=20),
    )

    frame = pd.read_csv(output_dir / "paciente.csv")
    assert len(frame) == 20
    assert set(frame.columns) == {"id", "idade", "sexo", "cpf"}
