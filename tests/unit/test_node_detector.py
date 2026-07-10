import json
from pathlib import Path

from draftcraft.detectors import detect
from draftcraft.detectors.node import NodeDetector
from draftcraft.model import Confidence

FIXTURES = Path(__file__).parent.parent / "fixtures"


def test_manifest_metadata_is_certain():
    facts = detect(FIXTURES / "node-express-app")
    assert facts is not None
    assert facts.ecosystem == "node"
    assert facts.name.value == "pinger"
    assert facts.name.confidence is Confidence.CERTAIN
    assert facts.version.value == "2.3.1"
    assert facts.summary.value == "Ping dashboards over HTTP"


def test_bin_entries_become_apps():
    facts = detect(FIXTURES / "node-express-app")
    assert [app.name for app in facts.apps] == ["pinger"]
    assert facts.apps[0].command.value == "bin/pinger"


def test_runtime_dependencies_map_to_plugs_dev_dependencies_do_not():
    facts = detect(FIXTURES / "node-express-app")
    plugs = {plug.value for plug in facts.apps[0].plugs}
    assert plugs == {"network-bind", "network"}  # express, axios; eslint ignored


def test_npm_plugin_bundles_node():
    facts = detect(FIXTURES / "node-express-app")
    part = facts.parts[0]
    assert part.plugin.value == "npm"
    assert part.options["npm-include-node"].value is True
    # snapcraft rejects npm-include-node without a concrete node version.
    assert part.options["npm-node-version"].confidence is Confidence.GUESS


def test_scoped_name_is_stripped_and_downgraded(tmp_path):
    (tmp_path / "package.json").write_text(
        json.dumps({"name": "@acme/widget", "version": "1.0.0"})
    )
    facts = NodeDetector().detect(tmp_path)
    assert facts.name.value == "widget"


def test_string_bin_field_uses_package_name(tmp_path):
    (tmp_path / "package.json").write_text(
        json.dumps({"name": "solo", "version": "1.0.0", "bin": "./cli.js"})
    )
    facts = NodeDetector().detect(tmp_path)
    assert facts.apps[0].name == "solo"
    assert facts.apps[0].command.value == "bin/solo"


def test_invalid_json_is_not_detected(tmp_path):
    (tmp_path / "package.json").write_text("{not json")
    assert NodeDetector().detect(tmp_path) is None
