"""Detector for Node.js projects described by a package.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from draftcraft.detectors import base
from draftcraft.model import AppFacts, Fact, PartFacts, ProjectFacts


def _strip_scope(name: str) -> str:
    """Drop the npm scope from a package name ("@acme/tool" -> "tool")."""
    if name.startswith("@") and "/" in name:
        return name.split("/", 1)[1]
    return name


class NodeDetector:
    """Detects Node.js projects via package.json."""

    ecosystem = "node"

    def detect(self, project_dir: Path) -> ProjectFacts | None:
        """Return facts about the Node.js project in ``project_dir``, if any."""
        manifest_path = project_dir / "package.json"
        if not manifest_path.is_file():
            return None
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None
        if not isinstance(manifest, dict):
            return None
        return self._facts_from_manifest(manifest)

    def _facts_from_manifest(self, manifest: dict[str, Any]) -> ProjectFacts:
        """Build facts from a parsed package.json."""
        raw_name = _strip_scope(str(manifest.get("name", "")))
        name = base.name_fact(raw_name, "package.json name")

        if "version" in manifest:
            version = Fact.certain(str(manifest["version"]), "package.json version")
        else:
            version = Fact.guess("0.1", "no version found in package.json")

        summary = base.summary_fact(manifest.get("description"), "package.json")

        dependencies = [
            (base.normalize_snap_name(_strip_scope(dep)), dep)
            for dep in manifest.get("dependencies", {})
        ]
        plugs, build_packages, stage_packages = base.dependency_facts(self.ecosystem, dependencies)

        # "bin" maps command names to scripts; a bare string means one
        # command named after the package.
        bin_field = manifest.get("bin")
        if isinstance(bin_field, dict):
            commands = [str(command) for command in bin_field]
        elif isinstance(bin_field, str):
            commands = [raw_name]
        else:
            commands = []

        if commands:
            apps = [
                AppFacts(
                    name=base.normalize_snap_name(command),
                    command=Fact.inferred(
                        f"bin/{command}",
                        f"'bin' entry '{command}' in package.json, installed by the npm plugin",
                    ),
                    plugs=list(plugs),
                )
                for command in commands
            ]
        else:
            apps = [
                AppFacts(
                    name=name.value,
                    command=Fact.guess(
                        f"bin/{name.value}",
                        "no 'bin' entries found in package.json - set the command to "
                        "your app's entry point",
                    ),
                    plugs=list(plugs),
                )
            ]

        part = PartFacts(
            name=name.value,
            plugin=Fact.inferred("npm", "Node.js project detected via package.json"),
            source=Fact.inferred(".", "assumed the project root"),
            build_packages=build_packages,
            stage_packages=stage_packages,
            options={
                # Without this the snap has no node runtime at all.
                "npm-include-node": Fact.inferred(
                    True, "bundle a node runtime so the snap runs standalone"
                ),
                # snapcraft requires a concrete version when bundling node.
                "npm-node-version": Fact.guess(
                    "22.16.0", "pin the Node.js version to bundle - 22.x is the current LTS"
                ),
            },
        )

        return base.build_project_facts(
            self.ecosystem,
            name=name,
            version=version,
            summary=summary,
            apps=apps,
            parts=[part],
            manifest="package.json",
        )
