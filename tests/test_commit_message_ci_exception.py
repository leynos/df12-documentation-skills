"""Behavioural coverage for the documented empty CI commit exception."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = REPOSITORY_ROOT / "skills/commit-message/SKILL.md"
_INLINE_SUBJECT = "Run CI for milestone"
_FILE_BACKED_SUBJECT = "Run CI for Q4's release"
_EXCEPTION_SECTION = re.compile(
    r"^### Empty CI commit exception\n(?P<body>.*?)^### Why a file, not a string\n",
    flags=re.MULTILINE | re.DOTALL,
)
_BASH_BLOCK = re.compile(r"```bash\n(?P<script>.*?)```", flags=re.DOTALL)


def _exception_commands() -> tuple[str, str]:
    """Return the inline and file-backed guarded CI commands from the skill."""
    skill_text = SKILL_PATH.read_text(encoding="utf-8")
    section = _EXCEPTION_SECTION.search(skill_text)
    assert section is not None, "empty CI exception section must exist"
    commands = [
        match.group("script") for match in _BASH_BLOCK.finditer(section.group("body"))
    ]
    assert len(commands) == 2, "exception must document two guarded commands"
    return commands[0], commands[1]


def _environment(
    repository: Path, message_directory: Path | None = None
) -> dict[str, str]:
    """Return an isolated environment for Git and the documented shell blocks."""
    environment = os.environ.copy()
    environment["GIT_CONFIG_GLOBAL"] = os.devnull
    environment["GIT_CONFIG_SYSTEM"] = os.devnull
    environment["GIT_CONFIG_NOSYSTEM"] = "1"
    environment["GIT_CEILING_DIRECTORIES"] = str(repository.parent)
    environment.pop("GIT_CONFIG_COUNT", None)
    for key in tuple(environment):
        if key.startswith(("GIT_CONFIG_KEY_", "GIT_CONFIG_VALUE_")):
            environment.pop(key)
    if message_directory is None:
        environment.pop("COMMIT_MSG_DIR", None)
    else:
        environment["COMMIT_MSG_DIR"] = str(message_directory)
    return environment


def _git_executable() -> str:
    """Return the full path to Git or fail when it is unavailable."""
    git = shutil.which("git")
    assert git is not None, "git must be installed"
    return git


def _run_git(
    repository: Path,
    *args: str,
    message_directory: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run one Git command inside ``repository``."""
    return subprocess.run(
        [_git_executable(), *args],
        capture_output=True,
        check=False,
        cwd=repository,
        env=_environment(repository, message_directory),
        stdin=subprocess.DEVNULL,
        text=True,
    )


def _run_shell(
    script: str,
    repository: Path,
    message_directory: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run one documented shell block inside ``repository``."""
    shell = shutil.which("sh")
    assert shell is not None, "a POSIX shell is required"
    return subprocess.run(
        [shell, "-ec", script],
        capture_output=True,
        check=False,
        cwd=repository,
        env=_environment(repository, message_directory),
        stdin=subprocess.DEVNULL,
        text=True,
    )


def _revision(repository: Path) -> str:
    """Return the current HEAD revision."""
    result = _run_git(repository, "rev-parse", "HEAD")
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def _subject(repository: Path) -> str:
    """Return the current commit subject."""
    result = _run_git(repository, "log", "-1", "--format=%s", "HEAD")
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def _stage_change(repository: Path) -> None:
    """Write and stage one file so the index is non-empty."""
    (repository / "staged.txt").write_text("staged\n", encoding="utf-8")
    result = _run_git(repository, "add", "staged.txt")
    assert result.returncode == 0, result.stderr


def _write_message(message_directory: Path, subject: str) -> None:
    """Write a temporary commit message file."""
    message_directory.mkdir()
    (message_directory / "COMMIT_MSG.md").write_text(f"{subject}\n", encoding="utf-8")


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    """Create an isolated repository with one empty initial commit."""
    workspace = tmp_path / "repository"
    workspace.mkdir()
    for command in (
        ("init", "-q"),
        ("config", "user.name", "Test User"),
        ("config", "user.email", "test@example.invalid"),
        ("commit", "--allow-empty", "-m", "Initial commit"),
    ):
        result = _run_git(workspace, *command)
        assert result.returncode == 0, result.stderr
    return workspace


def test_empty_ci_command_creates_empty_commit(repository: Path) -> None:
    """The inline CI command creates an empty commit when nothing is staged."""
    inline_command, _ = _exception_commands()
    before = _revision(repository)
    result = _run_shell(inline_command, repository)
    assert result.returncode == 0, result.stderr
    assert _revision(repository) != before
    assert _subject(repository) == _INLINE_SUBJECT
    diff = _run_git(repository, "diff", "--quiet", "HEAD^", "HEAD")
    assert diff.returncode == 0, "the CI commit must not change the tree"


def test_empty_ci_command_refuses_staged_changes(repository: Path) -> None:
    """The inline CI command fails without committing staged content."""
    inline_command, _ = _exception_commands()
    before = _revision(repository)
    _stage_change(repository)
    result = _run_shell(inline_command, repository)
    assert result.returncode != 0
    assert _revision(repository) == before
    staged = _run_git(repository, "diff", "--cached", "--name-only")
    assert staged.stdout == "staged.txt\n"


def test_file_backed_ci_command_commits_literal_message(
    repository: Path, tmp_path: Path
) -> None:
    """The guarded -F fallback commits the file message literally."""
    _, file_backed_command = _exception_commands()
    message_directory = tmp_path / "messages"
    _write_message(message_directory, _FILE_BACKED_SUBJECT)
    before = _revision(repository)
    result = _run_shell(file_backed_command, repository, message_directory)
    assert result.returncode == 0, result.stderr
    assert _revision(repository) != before
    assert _subject(repository) == _FILE_BACKED_SUBJECT


def test_file_backed_ci_command_refuses_staged_changes(
    repository: Path, tmp_path: Path
) -> None:
    """The guarded -F fallback fails without committing staged content."""
    _, file_backed_command = _exception_commands()
    message_directory = tmp_path / "messages"
    _write_message(message_directory, _FILE_BACKED_SUBJECT)
    before = _revision(repository)
    _stage_change(repository)
    result = _run_shell(file_backed_command, repository, message_directory)
    assert result.returncode != 0
    assert _revision(repository) == before
    staged = _run_git(repository, "diff", "--cached", "--name-only")
    assert staged.stdout == "staged.txt\n"
