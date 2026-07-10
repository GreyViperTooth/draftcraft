"""Every YAML this repo generates or ships must satisfy Snap Store limits."""

import re
from pathlib import Path

import pytest
from ruamel.yaml import YAML

from draftcraft.detectors.base import normalize_snap_name

REPO = Path(__file__).parent.parent.parent
GOLDENS = sorted((REPO / "tests" / "goldens").glob("*.snapcraft.yaml"))
OWN_SNAPCRAFT = REPO / "snap" / "snapcraft.yaml"

# Lowercase letters, digits and single hyphens; must contain a letter and
# not start or end with a hyphen.
SNAP_NAME = re.compile(r"^(?=.*[a-z])[a-z0-9]+(?:-[a-z0-9]+)*$")

ALL_YAMLS = [*GOLDENS, OWN_SNAPCRAFT]


@pytest.mark.parametrize("path", ALL_YAMLS, ids=lambda p: p.name)
def test_snap_name_is_store_valid(path):
    data = YAML(typ="safe").load(path.read_text())
    assert SNAP_NAME.match(data["name"]), data["name"]
    assert len(data["name"]) <= 40


@pytest.mark.parametrize("path", ALL_YAMLS, ids=lambda p: p.name)
def test_version_is_a_short_string(path):
    data = YAML(typ="safe").load(path.read_text())
    assert isinstance(data["version"], str)
    assert 0 < len(data["version"]) <= 32


@pytest.mark.parametrize("path", ALL_YAMLS, ids=lambda p: p.name)
def test_summary_fits_the_store_limit(path):
    data = YAML(typ="safe").load(path.read_text())
    assert 0 < len(data["summary"]) <= 78


@pytest.mark.parametrize("path", ALL_YAMLS, ids=lambda p: p.name)
def test_required_top_level_fields_present(path):
    data = YAML(typ="safe").load(path.read_text())
    for field in ("name", "version", "summary", "description", "base", "confinement", "parts"):
        assert field in data, field


def test_normalization_enforces_the_name_length_limit():
    assert len(normalize_snap_name("x" * 100)) <= 40
    # Truncation must not leave a trailing hyphen.
    assert normalize_snap_name("a" * 39 + "-b").endswith("a")
