import shutil
import subprocess
import sys
from pathlib import Path

FIXTURES = Path(__file__).parent.parent / "fixtures"


def run_cli(*args, cwd=None):
    return subprocess.run(
        [sys.executable, "-m", "draftcraft", *args],
        capture_output=True,
        text=True,
        cwd=cwd,
        timeout=60,
    )


def test_help_exits_zero():
    result = run_cli("--help")
    assert result.returncode == 0
    assert "init" in result.stdout + result.stderr


def test_unknown_command_exits_nonzero():
    result = run_cli("frobnicate")
    assert result.returncode != 0


def test_init_writes_snapcraft_yaml(tmp_path):
    project = tmp_path / "proj"
    shutil.copytree(FIXTURES / "python-pep621-cli", project)
    result = run_cli("init", str(project))
    assert result.returncode == 0, result.stderr
    generated = project / "snapcraft.yaml"
    assert generated.is_file()
    assert "name: hello-cli" in generated.read_text()


def test_init_refuses_to_overwrite_without_force(tmp_path):
    project = tmp_path / "proj"
    shutil.copytree(FIXTURES / "python-pep621-cli", project)
    (project / "snapcraft.yaml").write_text("pre-existing")
    result = run_cli("init", str(project))
    assert result.returncode != 0
    assert (project / "snapcraft.yaml").read_text() == "pre-existing"
    result = run_cli("init", "--force", str(project))
    assert result.returncode == 0, result.stderr
    assert "name: hello-cli" in (project / "snapcraft.yaml").read_text()


def test_init_fails_cleanly_on_undetectable_project(tmp_path):
    result = run_cli("init", str(tmp_path))
    assert result.returncode != 0
    assert "No supported project detected" in result.stderr


def test_detect_reports_confidence(tmp_path):
    project = tmp_path / "proj"
    shutil.copytree(FIXTURES / "python-pep621-cli", project)
    result = run_cli("detect", str(project))
    assert result.returncode == 0, result.stderr
    assert "Ecosystem: python" in result.stdout
    assert "[certain]" in result.stdout
    assert "[inferred]" in result.stdout
