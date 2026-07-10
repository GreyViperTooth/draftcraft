"""Renderers turning ProjectFacts into craft files."""

from __future__ import annotations

from collections.abc import Callable

from draftcraft.model import ProjectFacts
from draftcraft.renderers.snapcraft import render_snapcraft

RENDERERS: dict[str, Callable[[ProjectFacts], str]] = {
    "snapcraft": render_snapcraft,
}
