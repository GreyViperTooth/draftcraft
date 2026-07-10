from pathlib import Path

from draftcraft.detectors import detect
from draftcraft.detectors.golang import GoDetector
from draftcraft.model import Confidence

FIXTURES = Path(__file__).parent.parent / "fixtures"


def test_name_comes_from_module_path():
    facts = detect(FIXTURES / "go-web-service")
    assert facts is not None
    assert facts.ecosystem == "go"
    assert facts.name.value == "gopher-fetch"
    assert facts.name.confidence is Confidence.INFERRED
    assert "github.com/example/gopher-fetch" in facts.name.source


def test_version_is_a_guess():
    facts = detect(FIXTURES / "go-web-service")
    assert facts.version.confidence is Confidence.GUESS


def test_direct_requirements_map_to_plugs_indirect_do_not():
    facts = detect(FIXTURES / "go-web-service")
    plugs = {plug.value for plug in facts.apps[0].plugs}
    assert plugs == {"network-bind"}  # gin; indirect deps ignored


def test_part_uses_go_plugin_with_toolchain_snap():
    facts = detect(FIXTURES / "go-web-service")
    part = facts.parts[0]
    assert part.plugin.value == "go"
    assert [snap.value for snap in part.build_snaps] == ["go/latest/stable"]


def test_binary_name_strips_major_version_suffix(tmp_path):
    (tmp_path / "go.mod").write_text("module github.com/acme/tool/v3\n\ngo 1.22\n")
    facts = GoDetector().detect(tmp_path)
    assert facts.name.value == "tool"
    assert facts.apps[0].command.value == "bin/tool"


def test_gomod_without_module_line_is_not_detected(tmp_path):
    (tmp_path / "go.mod").write_text("go 1.22\n")
    assert GoDetector().detect(tmp_path) is None
