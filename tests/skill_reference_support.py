"""Shared fixtures and helpers for bundled-reference contract tests.

``report_factory`` supplies the ``missing_report`` pytest fixture used by
``tests/test_skill_bundled_references.py`` and
``tests/test_skill_bundled_reference_blocks.py``. The helpers build a valid
temporary skill tree and invoke ``missing_bundled_problems`` from
``tests/skill_bundled_reference_scan.py`` to obtain diagnostics.
``materialise_skill`` and ``write_text`` create fixture files,
``report_expected`` and ``assert_missing`` check diagnostic text, and
``remove_companion_notes`` prepares a missing companion reference.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from skill_bundled_reference_scan import missing_bundled_problems

if TYPE_CHECKING:
    from collections.abc import Callable


def write_text(path: Path, text: str) -> None:
    """Create parent directories and write UTF-8 text to a file.

    Parameters
    ----------
    path : pathlib.Path
        Destination file; missing parent directories are created.
    text : str
        UTF-8 content to write.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def materialise_skill(skills_root: Path) -> Path:
    """Write a valid skill tree with local and companion references.

    Parameters
    ----------
    skills_root : pathlib.Path
        Directory under which the fixture skill tree is created.

    Returns
    -------
    pathlib.Path
        The owning skill directory for the fixture's ``first-skill``.
    """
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
    """Return a factory that reports problems for a fixture skill tree.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Directory in which each factory call creates its ``skills`` tree.

    Returns
    -------
    callable
        A callable accepting keyword-only ``markdown`` (optional Markdown text
        for the fixture manifest) and ``prepare`` (optional callable receiving
        the skills root before the manifest is written). It returns the list
        of missing bundled-reference diagnostics in ``relative:line: message``
        form.
    """

    def report(
        *,
        markdown: str | None = None,
        prepare: Callable[[Path], None] | None = None,
    ) -> list[str]:
        """Write a fixture skill tree and return its reference problems.

        Parameters
        ----------
        markdown : str | None
            Markdown replacing the fixture manifest when provided.
        prepare : callable | None
            Optional callable receiving the skills root before the manifest.

        Returns
        -------
        list[str]
            Missing bundled-reference diagnostics for the fixture tree.
        """
        skills_root = tmp_path / "skills"
        skill = materialise_skill(skills_root)
        if prepare is not None:
            prepare(skills_root)
        if markdown is not None:
            write_text(skill / "SKILL.md", markdown)
        return missing_bundled_problems(skills_root)

    return report


def report_expected(report: str, line: int = 1) -> str:
    """Return the expected diagnostic for one missing reference.

    Parameters
    ----------
    report : str
        Missing reference path, with or without a ``.md`` suffix.
    line : int, default 1
        Physical line number reported in the diagnostic.

    Returns
    -------
    str
        Diagnostic naming the first-skill manifest and resolved missing path.
    """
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
    """Raise AssertionError when markdown does not report exactly expected.

    Parameters
    ----------
    missing_report : callable
        Factory from :func:`report_factory` accepting keyword ``markdown``.
    markdown : str
        Manifest Markdown to scan.
    expected : str
        The single expected diagnostic line.
    message : str
        Assertion message used when the report differs.

    Raises
    ------
    AssertionError
        If the report contains anything other than the expected diagnostic.
    """
    report = missing_report(markdown=markdown)
    if report != [expected]:
        raise AssertionError(message)


def remove_companion_notes(skills_root: Path) -> None:
    """Remove the companion reference while keeping its manifest valid.

    Parameters
    ----------
    skills_root : pathlib.Path
        Directory containing the companion fixture skill.
    """
    write_text(skills_root / "companion/SKILL.md", "# Companion\n")
    (skills_root / "companion/references/notes.md").unlink()
