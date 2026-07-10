"""Shared building blocks for detectors."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Protocol

from draftcraft import mappings
from draftcraft.model import AppFacts, Confidence, Fact, PartFacts, ProjectFacts

# Snap names may only contain lowercase letters, digits and hyphens.
_INVALID_SNAP_CHARS = re.compile(r"[^a-z0-9-]+")


class Detector(Protocol):
    """A project-type detector."""

    ecosystem: str

    def detect(self, project_dir: Path) -> ProjectFacts | None:
        """Return facts about the project in ``project_dir``, or None."""
        ...


# The store rejects snap names longer than 40 characters.
_MAX_SNAP_NAME_LENGTH = 40


def normalize_snap_name(name: str) -> str:
    """Convert an ecosystem-specific project name to a valid snap name."""
    normalized = _INVALID_SNAP_CHARS.sub("-", name.lower().replace("_", "-"))
    return normalized[:_MAX_SNAP_NAME_LENGTH].strip("-")


def name_fact(raw_name: str, source: str) -> Fact[str]:
    """Derive the snap name, noting when normalization changed it."""
    if not raw_name:
        return Fact.guess("my-app", f"no name found in {source}")
    normalized = normalize_snap_name(raw_name)
    if normalized != raw_name:
        return Fact.inferred(normalized, f"normalized from '{raw_name}' in {source}")
    return Fact.certain(normalized, source)


def summary_fact(description: object, source: str) -> Fact[str]:
    """Use the manifest description as the snap summary when present."""
    if description:
        return Fact.certain(str(description), f"{source} description")
    return Fact.guess("A brief summary of your application", f"no description in {source}")


def dependency_facts(
    ecosystem: str, dependencies: list[tuple[str, str]]
) -> tuple[list[Fact[str]], list[Fact[str]], list[Fact[str]]]:
    """Map dependencies to (plugs, build-packages, stage-packages) facts.

    Each dependency is a ``(lookup_key, display_name)`` pair: the key is
    the normalized name used against the knowledge base, the display name
    is what provenance comments show (e.g. the original Go module path).
    Duplicate targets are deduplicated; the first dependency that implied
    a target provides its provenance.
    """
    plugs: dict[str, Fact[str]] = {}
    build_packages: dict[str, Fact[str]] = {}
    stage_packages: dict[str, Fact[str]] = {}
    for key, display in dependencies:
        for plug in mappings.plugs_for(ecosystem, key):
            plugs.setdefault(plug, Fact.inferred(plug, f"from dependency '{display}'"))
        for package in mappings.build_packages_for(ecosystem, key):
            build_packages.setdefault(
                package, Fact.inferred(package, f"build dependency of '{display}'")
            )
        for package in mappings.stage_packages_for(ecosystem, key):
            stage_packages.setdefault(
                package, Fact.inferred(package, f"runtime library for '{display}'")
            )
    return list(plugs.values()), list(build_packages.values()), list(stage_packages.values())


def build_project_facts(
    ecosystem: str,
    *,
    name: Fact[str],
    version: Fact[str],
    summary: Fact[str],
    apps: list[AppFacts],
    parts: list[PartFacts],
    manifest: str,
) -> ProjectFacts:
    """Assemble ProjectFacts with the defaults every ecosystem shares."""
    if summary.confidence is Confidence.CERTAIN:
        description = Fact.inferred(
            summary.value, "reused the summary - expand with a longer description"
        )
    else:
        description = Fact.guess(
            "A longer description of your application", f"no description in {manifest}"
        )

    return ProjectFacts(
        ecosystem=ecosystem,
        name=name,
        version=version,
        summary=summary,
        description=description,
        base=Fact.inferred("core24", "defaulted to the current LTS base"),
        confinement=Fact.inferred("strict", "recommended default - relax only if needed"),
        grade=Fact.inferred("stable", "use 'devel' while iterating"),
        apps=apps,
        parts=parts,
    )
