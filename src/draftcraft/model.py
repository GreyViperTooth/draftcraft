"""Intermediate representation of detected project facts.

Detectors produce a :class:`ProjectFacts`, renderers consume it. Every
detected value is wrapped in a :class:`Fact` that records how confident
the detector was and where the value came from, so renderers can annotate
the generated file instead of presenting guesses as authoritative.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Generic, TypeVar

T = TypeVar("T")


class Confidence(enum.Enum):
    """How sure a detector is about a fact.

    CERTAIN: read directly from a project manifest.
    INFERRED: derived by a heuristic; the user should verify it.
    GUESS: a placeholder; the user must supply the real value.
    """

    CERTAIN = "certain"
    INFERRED = "inferred"
    GUESS = "guess"


@dataclass(frozen=True)
class Fact(Generic[T]):
    """A detected value with its confidence and provenance."""

    value: T
    confidence: Confidence
    source: str

    @classmethod
    def certain(cls, value: T, source: str) -> Fact[T]:
        """Create a fact read directly from a manifest."""
        return cls(value, Confidence.CERTAIN, source)

    @classmethod
    def inferred(cls, value: T, source: str) -> Fact[T]:
        """Create a fact derived by a heuristic."""
        return cls(value, Confidence.INFERRED, source)

    @classmethod
    def guess(cls, value: T, source: str) -> Fact[T]:
        """Create a placeholder fact the user must replace."""
        return cls(value, Confidence.GUESS, source)


@dataclass
class AppFacts:
    """A runnable entry point of the project."""

    name: str
    command: Fact[str]
    plugs: list[Fact[str]] = field(default_factory=list)


@dataclass
class PartFacts:
    """A buildable component of the project."""

    name: str
    plugin: Fact[str]
    source: Fact[str]
    build_packages: list[Fact[str]] = field(default_factory=list)
    build_snaps: list[Fact[str]] = field(default_factory=list)
    stage_packages: list[Fact[str]] = field(default_factory=list)
    #: Extra plugin-specific part properties, e.g. npm-include-node: true.
    options: dict[str, Fact[object]] = field(default_factory=dict)


@dataclass
class ProjectFacts:
    """Everything a detector learned about a project."""

    ecosystem: str
    name: Fact[str]
    version: Fact[str]
    summary: Fact[str]
    description: Fact[str]
    base: Fact[str]
    confinement: Fact[str]
    grade: Fact[str]
    apps: list[AppFacts] = field(default_factory=list)
    parts: list[PartFacts] = field(default_factory=list)
