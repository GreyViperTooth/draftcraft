"""Detector for Python projects described by a pyproject.toml.

Supports both PEP 621 ``[project]`` metadata and Poetry's
``[tool.poetry]`` layout.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

from draftcraft.detectors import base
from draftcraft.model import AppFacts, Fact, PartFacts, ProjectFacts

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

# Leading package name of a PEP 508 requirement string ("requests>=2" -> "requests").
_REQUIREMENT_NAME = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")


class PythonDetector:
    """Detects Python projects via pyproject.toml."""

    ecosystem = "python"

    def detect(self, project_dir: Path) -> ProjectFacts | None:
        """Return facts about the Python project in ``project_dir``, if any."""
        pyproject_path = project_dir / "pyproject.toml"
        if not pyproject_path.is_file():
            return None
        data = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))

        if "project" in data:
            return self._facts_from_pep621(data["project"])
        poetry = data.get("tool", {}).get("poetry")
        if poetry is not None:
            return self._facts_from_poetry(poetry)
        return None

    def _facts_from_pep621(self, project: dict[str, Any]) -> ProjectFacts:
        """Build facts from a PEP 621 ``[project]`` table."""
        name = base.name_fact(str(project.get("name", "")), "pyproject.toml [project] name")

        dynamic = project.get("dynamic", [])
        if "version" in project:
            version = Fact.certain(str(project["version"]), "pyproject.toml [project] version")
        elif "version" in dynamic:
            version = Fact.guess("0.1", "version is dynamic in pyproject.toml - set it explicitly")
        else:
            version = Fact.guess("0.1", "no version found in pyproject.toml")

        summary = base.summary_fact(project.get("description"), "pyproject.toml [project]")
        dependencies = [
            match.group(1)
            for dep in project.get("dependencies", [])
            if (match := _REQUIREMENT_NAME.match(str(dep)))
        ]
        scripts = list(project.get("scripts", {}))
        return self._assemble(name, version, summary, dependencies, scripts)

    def _facts_from_poetry(self, poetry: dict[str, Any]) -> ProjectFacts:
        """Build facts from a Poetry ``[tool.poetry]`` table."""
        name = base.name_fact(str(poetry.get("name", "")), "pyproject.toml [tool.poetry] name")

        if "version" in poetry:
            version = Fact.certain(str(poetry["version"]), "pyproject.toml [tool.poetry] version")
        else:
            version = Fact.guess("0.1", "no version found in pyproject.toml")

        summary = base.summary_fact(poetry.get("description"), "pyproject.toml [tool.poetry]")
        dependencies = [dep for dep in poetry.get("dependencies", {}) if dep != "python"]
        scripts = list(poetry.get("scripts", {}))
        return self._assemble(name, version, summary, dependencies, scripts)

    def _assemble(
        self,
        name: Fact[str],
        version: Fact[str],
        summary: Fact[str],
        dependencies: list[str],
        scripts: list[str],
    ) -> ProjectFacts:
        """Combine extracted metadata into ProjectFacts."""
        pairs = [(base.normalize_snap_name(dep), dep) for dep in dependencies]
        plugs, build_packages, stage_packages = base.dependency_facts(self.ecosystem, pairs)

        if scripts:
            apps = [
                AppFacts(
                    name=base.normalize_snap_name(script),
                    command=Fact.inferred(
                        f"bin/{script}",
                        f"console script '{script}' in pyproject.toml, installed by the "
                        "python plugin",
                    ),
                    plugs=list(plugs),
                )
                for script in scripts
            ]
        else:
            apps = [
                AppFacts(
                    name=name.value,
                    command=Fact.guess(
                        f"bin/{name.value}",
                        "no console scripts found in pyproject.toml - set the command to "
                        "your app's entry point",
                    ),
                    plugs=list(plugs),
                )
            ]

        part = PartFacts(
            name=name.value,
            plugin=Fact.inferred("python", "Python project detected via pyproject.toml"),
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
            manifest="pyproject.toml",
        )
