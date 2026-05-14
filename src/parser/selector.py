from __future__ import annotations

from dataclasses import dataclass


IDENTIFIER_PATTERNS = (
    "cpf",
    "cns",
    "rg",
    "nome",
    "mae",
    "pai",
    "telefone",
    "celular",
    "email",
    "logradouro",
    "endereco",
    "numero",
    "bairro",
    "cep",
    "documento",
    "cartao",
)

RELEVANT_PATTERNS = (
    "paciente",
    "atendimento",
    "consulta",
    "idade",
    "nascimento",
    "sexo",
    "genero",
    "pressao",
    "diagnostico",
    "cid",
    "proced",
    "exame",
    "data",
    "unidade",
    "classificacao",
    "risco",
    "evento",
    "clin",
)


@dataclass(frozen=True)
class FieldRole:
    role: str
    is_identifier: bool
    is_relevant: bool


def normalize_name(value: str) -> str:
    return value.lower().replace("-", "_").replace(" ", "_")


def infer_field_role(column_name: str, data_type: str = "") -> FieldRole:
    name = normalize_name(column_name)
    dtype = data_type.lower()
    is_identifier = any(pattern in name for pattern in IDENTIFIER_PATTERNS)
    is_relevant = any(pattern in name for pattern in RELEVANT_PATTERNS)

    if "date" in dtype or "timestamp" in dtype or name.startswith("dt_") or "data" in name:
        role = "date"
    elif "sexo" in name or "genero" in name:
        role = "sex"
    elif "idade" in name:
        role = "age"
    elif "nascimento" in name:
        role = "birth_date"
    elif "pressao" in name or "pa_" in name:
        role = "blood_pressure"
    elif "diagnostico" in name or "cid" in name:
        role = "diagnosis"
    elif "proced" in name:
        role = "procedure"
    elif "exame" in name:
        role = "exam"
    elif "unidade" in name or "estabelecimento" in name:
        role = "unit"
    elif "municip" in name or "cidade" in name:
        role = "municipality"
    elif name in {"uf", "sg_uf"} or "estado" in name:
        role = "state"
    elif "ibge" in name:
        role = "ibge_code"
    elif "risco" in name or "classificacao" in name:
        role = "classification"
    elif is_identifier:
        role = "synthetic_identifier"
    elif any(token in dtype for token in ("int", "numeric", "double", "real", "decimal")):
        role = "numeric"
    elif "bool" in dtype:
        role = "boolean"
    else:
        role = "categorical"

    return FieldRole(role=role, is_identifier=is_identifier, is_relevant=is_relevant)


def should_include_table(table: dict, include: list[str] | None, exclude: list[str] | None) -> bool:
    name = table["table_name"]
    if include and name not in include:
        return False
    if exclude and name in exclude:
        return False
    return True


def table_relevance_score(table: dict) -> int:
    table_name = normalize_name(table["table_name"])
    score = sum(5 for pattern in RELEVANT_PATTERNS if pattern in table_name)
    for column in table.get("columns", []):
        role = infer_field_role(column["column_name"], column.get("data_type", ""))
        if role.is_relevant:
            score += 2
        if role.is_identifier:
            score -= 1
    score += min(int(table.get("row_count") or 0), 1000) // 200
    return score
