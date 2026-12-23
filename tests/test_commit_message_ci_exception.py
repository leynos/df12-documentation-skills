"""Behavioural coverage for the documented empty CI commit exception.

The module reads ``skills/commit-message/SKILL.md``, extracts the two guarded
``bash`` commands from the "Empty CI commit exception" section, and runs them
in an isolated Git repository. It asserts that the inline command refuses to
commit staged content, that both commands create empty commits when the index
is clean, and that the file-backed fallback preserves quoted milestone names
literally. These checks guard the exception against regressions under the
``make test`` target.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = REPOSITORY_ROOT / "skills/commit-message/SKILL.md"
_INLINE_SUBJECT = "Run CI for milestone"
_FILE_BACKED_SUBJECT = "Run CI for Q4's release"
_STAGED_STATES = ("added", "modified", "deleted", "renamed", "mode")
_MILESTONE_NAMES = st.text(
    alphabet=st.characters(blacklist_categories=("Cc", "Cs", "Zl", "Zp")),
    min_size=1,
    max_size=24,
).filter(lambda name: name == name.strip())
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


def _require_git(repository: Path, *args: str) -> None:
    """Run one Git command and fail the test when it exits non-zero."""
    result = _run_git(repository, *args)
    assert result.returncode == 0, result.stderr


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


def _staged_status(repository: Path) -> str:
    """Return the staged status listing for refusal comparisons."""
    result = _run_git(repository, "diff", "--cached", "--no-relative", "--name-status")
    assert result.returncode == 0, result.stderr
    return result.stdout


def _stage_change(repository: Path) -> None:
    """Write and stage one file so the index is non-empty."""
    (repository / "staged.txt").write_text("staged\n", encoding="utf-8")
    _require_git(repository, "add", "staged.txt")


def _stage_state(repository: Path, state: str) -> None:
    """Stage one change of the requested kind."""
    match state:
        case "added":
            (repository / "added.txt").write_text("added\n", encoding="utf-8")
            _require_git(repository, "add", "added.txt")
        case "modified":
            (repository / "tracked.txt").write_text("modified\n", encoding="utf-8")
            _require_git(repository, "add", "tracked.txt")
        case "deleted":
            _require_git(repository, "rm", "--quiet", "tracked.txt")
        case "renamed":
            _require_git(repository, "mv", "rename-me.txt", "renamed.txt")
        case "mode":
            (repository / "tracked.txt").chmod(0o755)
            _require_git(repository, "add", "tracked.txt")
        case _:
            msg = f"unknown staged state: {state}"
            raise AssertionError(msg)


def _write_message(message_directory: Path, subject: str) -> None:
    """Write a temporary commit message file."""
    message_directory.mkdir()
    (message_directory / "COMMIT_MSG.md").write_text(f"{subject}\n", encoding="utf-8")


def _create_repository(root: Path) -> Path:
    """Create an isolated repository with tracked files and a baseline tag."""
    workspace = root / "repository"
    workspace.mkdir()
    (workspace / "tracked.txt").write_text("original\n", encoding="utf-8")
    (workspace / "rename-me.txt").write_text("rename\n", encoding="utf-8")
    for command in (
        ("init", "-q"),
        ("config", "user.name", "Test User"),
        ("config", "user.email", "test@example.invalid"),
        ("config", "core.fileMode", "true"),
        ("add", "tracked.txt", "rename-me.txt"),
        ("commit", "-m", "Initial commit"),
        ("tag", "baseline"),
    ):
        _require_git(workspace, *command)
    return workspace


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    """Create an isolated repository with tracked files and a baseline tag."""
    return _create_repository(tmp_path)


def _assert_guarded_refusal(command: str, state: str, index: int) -> None:
    """Assert that a staged state is refused and preserved by one command."""
    with tempfile.TemporaryDirectory(prefix=f"ci-{state}-{index}-") as directory:
        root = Path(directory)
        repository = _create_repository(root)
        message_directory = root / "messages"
        _write_message(message_directory, _FILE_BACKED_SUBJECT)
        _stage_state(repository, state)
        before = _revision(repository)
        staged_before = _staged_status(repository)
        assert staged_before, f"{state} must stage a change"
        result = _run_shell(command, repository, message_directory)
        assert result.returncode != 0, (state, index)
        assert _revision(repository) == before
        assert _staged_status(repository) == staged_before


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
    diff = _run_git(repository, "diff", "--quiet", "HEAD^", "HEAD")
    assert diff.returncode == 0, "the CI commit must not change the tree"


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


@given(state=st.sampled_from(_STAGED_STATES))
@settings(max_examples=15, deadline=None)
@example(state="added")
@example(state="modified")
@example(state="deleted")
@example(state="renamed")
@example(state="mode")
def test_guarded_ci_commands_refuse_generated_staged_states(state: str) -> None:
    """Generated staged states are refused by both guarded CI commands."""
    inline_command, file_backed_command = _exception_commands()
    for index, command in enumerate((inline_command, file_backed_command)):
        _assert_guarded_refusal(command, state, index)


@given(name=_MILESTONE_NAMES)
@settings(max_examples=20, deadline=None)
def test_file_backed_ci_command_preserves_generated_milestone_names(
    name: str,
) -> None:
    """The guarded -F fallback commits generated milestone names literally."""
    _, file_backed_command = _exception_commands()
    subject = f"Run CI for {name}"
    with tempfile.TemporaryDirectory(prefix="ci-literal-") as directory:
        root = Path(directory)
        repository = _create_repository(root)
        message_directory = root / "messages"
        _write_message(message_directory, subject)
        before = _revision(repository)
        result = _run_shell(file_backed_command, repository, message_directory)
        assert result.returncode == 0, result.stderr
        assert _revision(repository) != before
        assert _subject(repository) == subject
