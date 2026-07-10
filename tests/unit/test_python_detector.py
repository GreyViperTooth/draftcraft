from pathlib import Path

import pytest

from draftcraft.detectors import detect
from draftcraft.model import Confidence

FIXTURES = Path(__file__).parent.parent / "fixtures"


def test_undetectable_directory_returns_none(tmp_path):
    assert detect(tmp_path) is None


def test_pep621_metadata_is_certain():
    facts = detect(FIXTURES / "python-pep621-cli")
    assert facts is not None
    assert facts.ecosystem == "python"
    assert facts.version.value == "1.2.0"
    assert facts.version.confidence is Confidence.CERTAIN
    assert facts.summary.value == "Say hello from the command line"
    assert facts.summary.confidence is Confidence.CERTAIN


def test_underscore_name_is_normalized_and_downgraded():
    facts = detect(FIXTURES / "python-pep621-cli")
    assert facts.name.value == "hello-cli"
    assert facts.name.confidence is Confidence.INFERRED
    assert "hello_cli" in facts.name.source


def test_console_script_becomes_app():
    facts = detect(FIXTURES / "python-pep621-cli")
    assert len(facts.apps) == 1
    app = facts.apps[0]
    assert app.name == "hello"
    assert app.command.value == "bin/hello"
    assert app.command.confidence is Confidence.INFERRED


def test_dependencies_map_to_plugs_and_stage_packages():
    facts = detect(FIXTURES / "python-pep621-cli")
    plugs = {plug.value for plug in facts.apps[0].plugs}
    assert plugs == {"network"}  # requests -> network; psycopg2 -> network (deduplicated)
    stage = {pkg.value for pkg in facts.parts[0].stage_packages}
    assert stage == {"libpq5"}
    assert all(pkg.confidence is Confidence.INFERRED for pkg in facts.parts[0].stage_packages)


def test_poetry_layout_is_supported():
    facts = detect(FIXTURES / "python-poetry-web")
    assert facts is not None
    assert facts.name.value == "rockhopper"
    assert facts.name.confidence is Confidence.CERTAIN
    assert facts.version.value == "0.5.1"
    plugs = {plug.value for plug in facts.apps[0].plugs}
    assert plugs == {"network-bind"}


def test_dynamic_version_is_a_guess():
    facts = detect(FIXTURES / "python-pep621-dynamic")
    assert facts.version.confidence is Confidence.GUESS
    assert "dynamic" in facts.version.source


def test_no_scripts_yields_todo_app():
    facts = detect(FIXTURES / "python-pep621-dynamic")
    assert len(facts.apps) == 1
    assert facts.apps[0].command.confidence is Confidence.GUESS


@pytest.mark.parametrize("field", ["base", "confinement", "grade"])
def test_defaults_are_marked_inferred_not_certain(field):
    facts = detect(FIXTURES / "python-pep621-cli")
    assert getattr(facts, field).confidence is Confidence.INFERRED
