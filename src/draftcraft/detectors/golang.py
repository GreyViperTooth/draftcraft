"""Detector for Go projects described by a go.mod."""

from __future__ import annotations

import re
from pathlib import Path

from draftcraft.detectors import base
from draftcraft.model import AppFacts, Fact, PartFacts, ProjectFacts

_MODULE = re.compile(r"^module\s+(\S+)", re.MULTILINE)
# Requirement lines, both inside "require ( ... )" blocks and standalone:
# "github.com/gin-gonic/gin v1.10.0" (optionally "// indirect").
_REQUIREMENT = re.compile(r"^\s*(?:require\s+)?([\w./-]+)\s+v[\w.+-]+(.*)$", re.MULTILINE)
_MAJOR_SUFFIX = re.compile(r"/v\d+$")


class GoDetector:
    """Detects Go projects via go.mod."""

    ecosystem = "go"

    def detect(self, project_dir: Path) -> ProjectFacts | None:
        """Return facts about the Go project in ``project_dir``, if any."""
        gomod_path = project_dir / "go.mod"
        if not gomod_path.is_file():
            return None
        gomod = gomod_path.read_text(encoding="utf-8")

        module_match = _MODULE.search(gomod)
        if module_match is None:
            return None
        module = module_match.group(1)

        # The binary `go install` produces is named after the last path
        # element of the module (minus any /vN major-version suffix).
        binary = _MAJOR_SUFFIX.sub("", module).rsplit("/", 1)[-1]
        raw_name = base.normalize_snap_name(binary)
        if raw_name == binary and "/" not in module:
            name = Fact.certain(raw_name, "go.mod module")
        else:
            name = Fact.inferred(raw_name, f"last path element of module '{module}' in go.mod")

        version = Fact.guess(
            "0.1", "go.mod does not declare a project version - set it explicitly"
        )
        summary = base.summary_fact(None, "go.mod")

        dependencies = [
            (base.normalize_snap_name(_MAJOR_SUFFIX.sub("", requirement)), requirement)
            for requirement, trailer in _REQUIREMENT.findall(gomod)
            if "indirect" not in trailer
        ]
        plugs, build_packages, stage_packages = base.dependency_facts(self.ecosystem, dependencies)

        apps = [
            AppFacts(
                name=name.value,
                command=Fact.inferred(
                    f"bin/{binary}",
                    f"the go plugin installs the module's binary as '{binary}'",
                ),
                plugs=list(plugs),
            )
        ]

        part = PartFacts(
            name=name.value,
            plugin=Fact.inferred("go", "Go project detected via go.mod"),
            source=Fact.inferred(".", "assumed the project root"),
            build_packages=build_packages,
            build_snaps=[
                Fact.inferred("go/latest/stable", "the go plugin needs a Go toolchain to build")
            ],
            stage_packages=stage_packages,
        )

        return base.build_project_facts(
            self.ecosystem,
            name=name,
            version=version,
            summary=summary,
            apps=apps,
            parts=[part],
            manifest="go.mod",
        )
