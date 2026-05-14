from __future__ import annotations


def percentage(count: float, total: float) -> float:
    if total <= 0:
        return 0.0
    return round((count / total) * 100, 4)


def rate_per_1000(count: float, population: float) -> float:
    if population <= 0:
        return 0.0
    return round((count / population) * 1000, 4)


def percentage_difference(synthetic_value: float, public_value: float) -> float:
    if public_value == 0:
        return 0.0
    return round(((synthetic_value - public_value) / public_value) * 100, 4)


def incidence_record(label: str, count: int, total: int, population: int | None = None) -> dict:
    base_population = population if population is not None else total
    return {
        "label": label,
        "count": int(count),
        "percentage": percentage(count, total),
        "rate_per_1000": rate_per_1000(count, base_population or total),
    }
