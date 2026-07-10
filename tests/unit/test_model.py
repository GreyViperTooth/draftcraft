from draftcraft.model import Confidence, Fact


def test_fact_constructors_set_confidence():
    assert Fact.certain("x", "src").confidence is Confidence.CERTAIN
    assert Fact.inferred("x", "src").confidence is Confidence.INFERRED
    assert Fact.guess("x", "src").confidence is Confidence.GUESS


def test_fact_records_provenance():
    fact = Fact.certain("1.2.0", "pyproject.toml [project] version")
    assert fact.value == "1.2.0"
    assert fact.source == "pyproject.toml [project] version"
