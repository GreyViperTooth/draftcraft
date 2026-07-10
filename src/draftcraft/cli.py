"""Command-line interface, built on craft-cli like the craft tools themselves."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from craft_cli import (
    ArgumentParsingError,
    BaseCommand,
    CommandGroup,
    CraftError,
    Dispatcher,
    EmitterMode,
    ProvideHelpException,
    emit,
)

from draftcraft import __version__, detectors, renderers
from draftcraft.model import ProjectFacts


def _detect_or_fail(project_dir: Path) -> ProjectFacts:
    """Detect the project in a directory or raise a user-facing error."""
    if not project_dir.is_dir():
        raise CraftError(f"'{project_dir}' is not a directory.")
    facts = detectors.detect(project_dir)
    if facts is None:
        raise CraftError(
            f"No supported project detected in '{project_dir}'. "
            "draftcraft currently understands Python projects with a pyproject.toml."
        )
    return facts


class InitCommand(BaseCommand):
    """Generate a craft file for the current project."""

    name = "init"
    help_msg = "Generate a draft craft file for a project directory"
    overview = (
        "Inspect a project directory, detect its ecosystem, and write an "
        "annotated draft craft file next to it. Values draftcraft could not "
        "read directly from the project's own metadata are marked with "
        "'verify:' or 'TODO:' comments."
    )

    def fill_parser(self, parser: argparse.ArgumentParser) -> None:
        """Add the init command's arguments."""
        parser.add_argument(
            "project_dir",
            nargs="?",
            type=Path,
            default=Path("."),
            help="project directory to inspect (default: current directory)",
        )
        parser.add_argument(
            "--format",
            choices=sorted(renderers.RENDERERS),
            default="snapcraft",
            help="craft file format to generate (default: snapcraft)",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="overwrite an existing generated file",
        )

    def run(self, parsed_args: argparse.Namespace) -> None:
        """Detect the project and write the generated file."""
        project_dir: Path = parsed_args.project_dir
        facts = _detect_or_fail(project_dir)
        content = renderers.RENDERERS[parsed_args.format](facts)

        target = project_dir / f"{parsed_args.format}.yaml"
        if target.exists() and not parsed_args.force:
            raise CraftError(f"'{target}' already exists. Use --force to overwrite it.")
        target.write_text(content, encoding="utf-8")
        emit.message(f"Wrote {target} (detected: {facts.ecosystem} project).")
        emit.message("Review 'verify:' comments and complete 'TODO:' items before building.")


class DetectCommand(BaseCommand):
    """Report what draftcraft can detect about a project."""

    name = "detect"
    help_msg = "Show detected project facts and their confidence"
    overview = (
        "Inspect a project directory and report every fact draftcraft would "
        "use to generate a craft file, along with its confidence level and "
        "the evidence it came from, without writing anything."
    )

    def fill_parser(self, parser: argparse.ArgumentParser) -> None:
        """Add the detect command's arguments."""
        parser.add_argument(
            "project_dir",
            nargs="?",
            type=Path,
            default=Path("."),
            help="project directory to inspect (default: current directory)",
        )

    def run(self, parsed_args: argparse.Namespace) -> None:
        """Print the detection report."""
        facts = _detect_or_fail(parsed_args.project_dir)
        emit.message(f"Ecosystem: {facts.ecosystem}")
        for label in ("name", "version", "summary", "base", "confinement", "grade"):
            fact = getattr(facts, label)
            emit.message(f"  {label}: {fact.value!r} [{fact.confidence.value}] {fact.source}")
        for app in facts.apps:
            emit.message(f"  app '{app.name}':")
            emit.message(
                f"    command: {app.command.value!r} "
                f"[{app.command.confidence.value}] {app.command.source}"
            )
            for plug in app.plugs:
                emit.message(f"    plug: {plug.value} [{plug.confidence.value}] {plug.source}")
        for part in facts.parts:
            emit.message(f"  part '{part.name}':")
            emit.message(
                f"    plugin: {part.plugin.value} "
                f"[{part.plugin.confidence.value}] {part.plugin.source}"
            )
            for kind, package_facts in (
                ("build-package", part.build_packages),
                ("build-snap", part.build_snaps),
                ("stage-package", part.stage_packages),
            ):
                for package in package_facts:
                    emit.message(
                        f"    {kind}: {package.value} "
                        f"[{package.confidence.value}] {package.source}"
                    )


class VersionCommand(BaseCommand):
    """Show the draftcraft version."""

    name = "version"
    help_msg = "Show the draftcraft version"
    overview = "Show the draftcraft version."

    def run(self, parsed_args: argparse.Namespace) -> None:
        """Print the version."""
        emit.message(f"draftcraft {__version__}")


COMMAND_GROUPS = [
    CommandGroup("Generate", [InitCommand, DetectCommand]),
    CommandGroup("Other", [VersionCommand]),
]


def main() -> int:
    """Run the draftcraft CLI."""
    emit.init(EmitterMode.BRIEF, "draftcraft", f"Starting draftcraft {__version__}")
    try:
        dispatcher = Dispatcher(
            "draftcraft",
            COMMAND_GROUPS,
            summary="Generate draft craft files by inspecting your project",
        )
        dispatcher.pre_parse_args(sys.argv[1:])
        dispatcher.load_command(None)
        dispatcher.run()
    except ProvideHelpException as err:
        print(err)
        emit.ended_ok()
        return 0
    except ArgumentParsingError as err:
        print(err, file=sys.stderr)
        emit.ended_ok()
        return 64
    except CraftError as err:
        emit.error(err)
        return err.retcode
    except KeyboardInterrupt as exc:
        error = CraftError("Interrupted.")
        error.__cause__ = exc
        emit.error(error)
        return 130
    emit.ended_ok()
    return 0
