"""Shared fixtures and helpers for bundled-reference contract tests."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from skill_bundled_reference_scan import missing_bundled_problems

if TYPE_CHECKING:
    from collections.abc import Callable


def write_text(path: Path, text: str) -> None:
    """Create parent directories and write UTF-8 text to a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def materialise_skill(skills_root: Path) -> Path:
    """Write a valid skill tree with local and companion references."""
    skill = skills_root / "first-skill"
    companion = skills_root / "companion"
    write_text(skill / "SKILL.md", "# First\n\nRead `references/guide.md`.\n")
    write_text(
        skill / "references/guide.md",
        "# Guide\n\nRead `../SKILL.md` and "
        "[the guide](../references/guide.md#guide).\n",
    )
    write_text(companion / "SKILL.md", "# Companion\n\nRead `references/notes.md`.\n")
    write_text(companion / "references/notes.md", "# Notes\n")
    return skill


def report_factory(tmp_path: Path) -> Callable[..., list[str]]:
    """Return a factory that reports problems for a fixture skill tree."""

    def report(
        *,
        markdown: str | None = None,
        prepare: Callable[[Path], None] | None = None,
    ) -> list[str]:
        """Write a fixture skill tree and return its reference problems."""
        skills_root = tmp_path / "skills"
        skill = materialise_skill(skills_root)
        if prepare is not None:
            prepare(skills_root)
        if markdown is not None:
            write_text(skill / "SKILL.md", markdown)
        return missing_bundled_problems(skills_root)

    return report


def report_expected(report: str, line: int = 1) -> str:
    """Return the expected diagnostic for one missing reference."""
    missing = report if Path(report).suffix else f"{report}.md"
    return (
        f"first-skill/SKILL.md:{line}: {report} resolves to missing "
        f"first-skill/{missing}"
    )


def assert_missing(
    missing_report: Callable[..., list[str]],
    markdown: str,
    expected: str,
    message: str,
) -> None:
    """Raise AssertionError when markdown does not report exactly expected."""
    report = missing_report(markdown=markdown)
    if report != [expected]:
        raise AssertionError(message)


def remove_companion_notes(skills_root: Path) -> None:
    """Remove the companion reference while keeping its manifest valid."""
    write_text(skills_root / "companion/SKILL.md", "# Companion\n")
    (skills_root / "companion/references/notes.md").unlink()
