import json
from pathlib import Path

from draftcraft.detectors import detect

FIXTURES = Path(__file__).parent.parent / "fixtures"


def test_polyglot_repo_prefers_python(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "py-side"\nversion = "1.0"\n')
    (tmp_path / "package.json").write_text(json.dumps({"name": "js-side", "version": "1.0.0"}))
    facts = detect(tmp_path)
    assert facts.ecosystem == "python"


def test_every_fixture_is_detected_by_the_expected_ecosystem():
    expected = {
        "python-pep621-cli": "python",
        "python-poetry-web": "python",
        "python-pep621-dynamic": "python",
        "node-express-app": "node",
        "go-web-service": "go",
        "rust-cli": "rust",
    }
    for fixture, ecosystem in expected.items():
        facts = detect(FIXTURES / fixture)
        assert facts is not None, fixture
        assert facts.ecosystem == ecosystem, fixture
