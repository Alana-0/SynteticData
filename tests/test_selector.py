from src.parser.selector import infer_field_role, table_relevance_score


def test_infer_field_role_marks_identifier() -> None:
    role = infer_field_role("cpf_paciente", "character varying")
    assert role.is_identifier is True
    assert role.role == "synthetic_identifier"


def test_infer_field_role_detects_age() -> None:
    role = infer_field_role("idade", "integer")
    assert role.role == "age"
    assert role.is_relevant is True


def test_table_relevance_score_prefers_clinical_columns() -> None:
    table = {
        "table_name": "atendimento",
        "row_count": 100,
        "columns": [
            {"column_name": "idade", "data_type": "integer"},
            {"column_name": "sexo", "data_type": "text"},
        ],
    }
    assert table_relevance_score(table) > 0
