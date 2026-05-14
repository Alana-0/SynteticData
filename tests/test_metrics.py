from backend.analytics.metrics import incidence_record, percentage, percentage_difference, rate_per_1000


def test_percentage() -> None:
    assert percentage(25, 100) == 25.0
    assert percentage(1, 0) == 0.0


def test_rate_per_1000() -> None:
    assert rate_per_1000(5, 100) == 50.0
    assert rate_per_1000(5, 0) == 0.0


def test_percentage_difference() -> None:
    assert percentage_difference(120, 100) == 20.0
    assert percentage_difference(80, 100) == -20.0
    assert percentage_difference(80, 0) == 0.0


def test_incidence_record() -> None:
    record = incidence_record("A", 10, 50)
    assert record["label"] == "A"
    assert record["count"] == 10
    assert record["percentage"] == 20.0
    assert record["rate_per_1000"] == 200.0
