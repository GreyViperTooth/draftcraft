"""Loader for the dependency knowledge base shipped with draftcraft.

The knowledge base is plain YAML data (``src/draftcraft/data/``), not
code, so coverage can be extended without touching the detectors. Each
file maps ecosystem -> normalized dependency name -> list of targets.
"""

from __future__ import annotations

from functools import cache
from importlib import resources

from ruamel.yaml import YAML


@cache
def load_mapping(name: str) -> dict[str, dict[str, list[str]]]:
    """Load a mapping file from the packaged knowledge base.

    Args:
        name: file name inside ``draftcraft/data``, e.g. ``plugs.yaml``.

    Returns:
        A dict mapping ecosystem -> dependency name -> list of strings.
    """
    text = (
        resources.files("draftcraft").joinpath("data").joinpath(name).read_text(encoding="utf-8")
    )
    loaded = YAML(typ="safe").load(text) or {}
    return {
        str(ecosystem): {
            str(dep): [str(item) for item in targets or []]
            for dep, targets in (entries or {}).items()
        }
        for ecosystem, entries in loaded.items()
    }


def plugs_for(ecosystem: str, dependency: str) -> list[str]:
    """Return the snap interfaces an app likely needs for a dependency."""
    return load_mapping("plugs.yaml").get(ecosystem, {}).get(dependency, [])


def build_packages_for(ecosystem: str, dependency: str) -> list[str]:
    """Return the Ubuntu packages needed to build a dependency from source."""
    return load_mapping("build-packages.yaml").get(ecosystem, {}).get(dependency, [])


def stage_packages_for(ecosystem: str, dependency: str) -> list[str]:
    """Return the Ubuntu packages to stage for a dependency's runtime."""
    return load_mapping("stage-packages.yaml").get(ecosystem, {}).get(dependency, [])
