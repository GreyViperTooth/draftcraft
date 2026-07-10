from pathlib import Path

from draftcraft.detectors import detect
from draftcraft.detectors.rust import RustDetector
from draftcraft.model import Confidence

FIXTURES = Path(__file__).parent.parent / "fixtures"


def test_package_metadata_is_certain():
    facts = detect(FIXTURES / "rust-cli")
    assert facts is not None
    assert facts.ecosystem == "rust"
    assert facts.name.value == "ferris-fetch"
    assert facts.name.confidence is Confidence.INFERRED  # normalized from ferris_fetch
    assert facts.version.value == "0.4.2"
    assert facts.version.confidence is Confidence.CERTAIN


def test_default_binary_is_named_after_package():
    facts = detect(FIXTURES / "rust-cli")
    assert facts.apps[0].command.value == "bin/ferris_fetch"


def test_dependencies_map_to_plugs_and_packages():
    facts = detect(FIXTURES / "rust-cli")
    plugs = {plug.value for plug in facts.apps[0].plugs}
    assert plugs == {"network"}  # reqwest
    part = facts.parts[0]
    assert {pkg.value for pkg in part.build_packages} == {"libssl-dev", "pkg-config"}
    assert {pkg.value for pkg in part.stage_packages} == {"libssl3t64"}


def test_explicit_bin_targets_become_apps(tmp_path):
    (tmp_path / "Cargo.toml").write_text(
        '[package]\nname = "multi"\nversion = "1.0.0"\n\n'
        '[[bin]]\nname = "alpha"\n\n[[bin]]\nname = "beta"\n'
    )
    facts = RustDetector().detect(tmp_path)
    assert [app.name for app in facts.apps] == ["alpha", "beta"]


def test_workspace_only_cargo_toml_is_not_detected(tmp_path):
    (tmp_path / "Cargo.toml").write_text('[workspace]\nmembers = ["crates/*"]\n')
    assert RustDetector().detect(tmp_path) is None


def test_workspace_inherited_version_is_a_guess(tmp_path):
    (tmp_path / "Cargo.toml").write_text('[package]\nname = "member"\nversion.workspace = true\n')
    facts = RustDetector().detect(tmp_path)
    assert facts.version.confidence is Confidence.GUESS
