from pathlib import Path

import pytest
from ruamel.yaml import YAML

from draftcraft.detectors import detect
from draftcraft.renderers.snapcraft import render_snapcraft

FIXTURES = Path(__file__).parent.parent / "fixtures"
GOLDENS = Path(__file__).parent.parent / "goldens"

GOLDEN_CASES = [
    "python-pep621-cli",
    "python-poetry-web",
    "node-express-app",
    "go-web-service",
    "rust-cli",
]


@pytest.mark.parametrize("fixture", GOLDEN_CASES)
def test_rendered_output_matches_golden(fixture):
    facts = detect(FIXTURES / fixture)
    rendered = render_snapcraft(facts)
    golden = (GOLDENS / f"{fixture}.snapcraft.yaml").read_text(encoding="utf-8")
    assert rendered == golden


@pytest.mark.parametrize("fixture", GOLDEN_CASES)
def test_rendered_output_is_valid_yaml(fixture):
    facts = detect(FIXTURES / fixture)
    loaded = YAML(typ="safe").load(render_snapcraft(facts))
    for required in ("name", "version", "summary", "description", "base", "confinement"):
        assert required in loaded


def test_version_is_a_string_not_a_float():
    facts = detect(FIXTURES / "python-pep621-cli")
    loaded = YAML(typ="safe").load(render_snapcraft(facts))
    assert loaded["version"] == "1.2.0"
    assert isinstance(loaded["version"], str)


def test_certain_facts_have_no_comment_markers():
    facts = detect(FIXTURES / "python-poetry-web")
    rendered = render_snapcraft(facts)
    # 'rockhopper' name comes straight from the manifest: its line must be clean.
    name_line = next(line for line in rendered.splitlines() if line.startswith("name:"))
    assert "verify" not in name_line
    assert "TODO" not in name_line


def test_inferred_and_guessed_facts_are_annotated():
    facts = detect(FIXTURES / "python-pep621-cli")
    rendered = render_snapcraft(facts)
    assert "# verify:" in rendered
    base_line = next(line for line in rendered.splitlines() if line.startswith("base:"))
    assert "verify" in base_line
