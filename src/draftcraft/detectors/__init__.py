"""Project detectors.

Each detector inspects a project directory and, if it recognizes the
ecosystem, returns a :class:`~draftcraft.model.ProjectFacts`. Detectors
are tried in registration order; the first match wins, so in a polyglot
repository the earlier ecosystem takes precedence.
"""

from __future__ import annotations

from pathlib import Path

from draftcraft.detectors.base import Detector
from draftcraft.detectors.golang import GoDetector
from draftcraft.detectors.node import NodeDetector
from draftcraft.detectors.python import PythonDetector
from draftcraft.detectors.rust import RustDetector
from draftcraft.model import ProjectFacts

DETECTORS: list[Detector] = [
    PythonDetector(),
    NodeDetector(),
    GoDetector(),
    RustDetector(),
]


def detect(project_dir: Path) -> ProjectFacts | None:
    """Run all detectors against a directory, returning the first match."""
    for detector in DETECTORS:
        facts = detector.detect(project_dir)
        if facts is not None:
            return facts
    return None
