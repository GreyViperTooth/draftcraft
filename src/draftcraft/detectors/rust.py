"""Detector for Rust projects described by a Cargo.toml."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from draftcraft.detectors import base
from draftcraft.model import AppFacts, Fact, PartFacts, ProjectFacts

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


class RustDetector:
    """Detects Rust projects via Cargo.toml."""

    ecosystem = "rust"

    def detect(self, project_dir: Path) -> ProjectFacts | None:
        """Return facts about the Rust project in ``project_dir``, if any."""
        cargo_path = project_dir / "Cargo.toml"
        if not cargo_path.is_file():
            return None
        data = tomllib.loads(cargo_path.read_text(encoding="utf-8"))
        package = data.get("package")
        if not isinstance(package, dict):
            # A [workspace]-only Cargo.toml has no single package to draft.
            return None
        return self._facts_from_cargo(package, data)

    def _facts_from_cargo(self, package: dict[str, Any], data: dict[str, Any]) -> ProjectFacts:
        """Build facts from a parsed Cargo.toml."""
        raw_name = str(package.get("name", ""))
        name = base.name_fact(raw_name, "Cargo.toml [package] name")

        if isinstance(package.get("version"), str):
            version = Fact.certain(str(package["version"]), "Cargo.toml [package] version")
        else:
            # version.workspace = true and friends resolve outside this file.
            version = Fact.guess(
                "0.1", "version is not a literal in Cargo.toml - set it explicitly"
            )

        summary = base.summary_fact(package.get("description"), "Cargo.toml [package]")

        dependencies = [
            (base.normalize_snap_name(dep), dep) for dep in data.get("dependencies", {})
        ]
        plugs, build_packages, stage_packages = base.dependency_facts(self.ecosystem, dependencies)

        # Explicit [[bin]] targets override the default binary named after
        # the package.
        binaries = [
            str(bin_table["name"])
            for bin_table in data.get("bin", [])
            if isinstance(bin_table, dict) and "name" in bin_table
        ] or [raw_name]

        apps = [
            AppFacts(
                name=base.normalize_snap_name(binary),
                command=Fact.inferred(
                    f"bin/{binary}",
                    f"cargo builds the binary target '{binary}', installed by the rust plugin",
                ),
                plugs=list(plugs),
            )
            for binary in binaries
        ]

        part = PartFacts(
            name=name.value,
            plugin=Fact.inferred("rust", "Rust project detected via Cargo.toml"),
            source=Fact.inferred(".", "assumed the project root"),
            build_packages=build_packages,
            stage_packages=stage_packages,
        )

        return base.build_project_facts(
            self.ecosystem,
            name=name,
            version=version,
            summary=summary,
            apps=apps,
            parts=[part],
            manifest="Cargo.toml",
        )
