"""Scan skill Markdown for prohibited and missing bundled references.

Inline ``references/``, ``assets/``, ``scripts/`` or ``templates/`` paths are
relative to the owning skill directory. Qualified Markdown destinations and
``../`` paths resolve from their source document, and companion-skill paths
must stay inside ``skills/``. No skill may use the ``/mnt/skills/`` prefix.

Examples
--------
>>> from pathlib import Path
>>> missing_bundled_problems(Path("skills"))
[]
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from skill_markdown_block_scan import scan_prose_blocks as _scan_prose_blocks
from skill_markdown_definitions import definition_label
from skill_markdown_references import MarkdownReference, references_in_block

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

PROHIBITED_PREFIX = "/mnt/skills/"
_BUNDLED_PREFIXES = ("references/", "assets/", "scripts/", "templates/")
_URL_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_EXTERNAL_REFERENCES = frozenset({
    (
        "tech-design-doc/references/architecture-contract.md",
        "references/execplan-template.md",
    ),
})


def _is_bundled_path(path: str) -> bool:
    """Return whether a path explicitly names a bundled skill file."""
    if _URL_SCHEME.match(path):
        return False
    return (
        path.startswith((*_BUNDLED_PREFIXES, "../", "./"))
        or path == "SKILL.md"
        or path.endswith("/SKILL.md")
    )


def _skill_root_for(source: Path, skills_root: Path) -> Path:
    """Return the owning skill directory for a Markdown source."""
    return skills_root / source.relative_to(skills_root).parts[0]


def _inline_base(path: str, source: Path, skill_root: Path) -> Path:
    """Return the base directory for an inline-code path reference."""
    if path.startswith(_BUNDLED_PREFIXES) or path == "SKILL.md":
        return skill_root
    return source.parent


def _resolved_target(
    path: str,
    base: Path,
    skills_root: Path,
) -> Path | None:
    """Resolve a bundled path, or return None when it is external."""
    if not _is_bundled_path(path):
        return None
    target = (base / path).resolve()
    if not target.is_relative_to(skills_root.resolve()):
        return None
    return target


def _missing_target(path: str, base: Path, skills_root: Path) -> str | None:
    """Return the skill-relative missing target for a bundled path."""
    target = _resolved_target(path, base, skills_root)
    if target is None or target.is_file():
        return None
    return target.relative_to(skills_root.resolve()).as_posix()


def _physical_line(line_map: list[tuple[int, int]], offset: int) -> int:
    """Return the physical line number containing a block offset."""
    for block_offset, number in reversed(line_map):
        if offset >= block_offset:
            return number
    return line_map[0][1]


def _block_candidates(
    references: list[MarkdownReference],
    source: Path,
    skill_root: Path,
) -> list[tuple[MarkdownReference, Path]]:
    """Return bundled candidates from a block with their base directories."""
    candidates: list[tuple[MarkdownReference, Path]] = []
    for reference in references:
        if not _is_bundled_path(reference.path):
            continue
        if reference.is_link:
            base = source.parent
        else:
            base = _inline_base(reference.path, source, skill_root)
        candidates.append((reference, base))
    return candidates


def _prohibited_problems(source: Path, skills_root: Path) -> list[str]:
    """Return one problem for each prohibited path prefix in a skill file."""
    relative = source.relative_to(skills_root).as_posix()
    return [
        f"{relative}:{number}: uses prohibited path prefix {PROHIBITED_PREFIX}"
        for number, line in enumerate(
            source.read_text(encoding="utf-8").splitlines(),
            1,
        )
        if PROHIBITED_PREFIX in line
    ]


def _bundled_problems(source: Path, skills_root: Path) -> list[str]:
    """Return one problem for each bundled reference that is missing."""
    relative = source.relative_to(skills_root).as_posix()
    skill_root = _skill_root_for(source, skills_root)
    lines = source.read_text(encoding="utf-8").splitlines()
    problems: list[str] = []
    blocks = _scan_prose_blocks(lines)
    definitions = frozenset(
        label for text, _ in blocks if (label := definition_label(text)) is not None
    )
    for text, line_map in blocks:
        references = references_in_block(text, definitions=definitions)
        for reference, base in _block_candidates(references, source, skill_root):
            if (relative, reference.reference) in _EXTERNAL_REFERENCES:
                continue
            missing = _missing_target(reference.path, base, skills_root)
            if missing is None:
                continue
            number = _physical_line(line_map, reference.offset)
            problems.append(
                f"{relative}:{number}: {reference.reference} resolves to "
                f"missing {missing}"
            )
    return problems


def _all_problems(
    skills_root: Path,
    finder: Callable[[Path, Path], list[str]],
) -> list[str]:
    """Return problems from a source finder across all skill Markdown."""
    problems: list[str] = []
    for source in sorted(skills_root.rglob("*.md")):
        problems.extend(finder(source, skills_root))
    return problems


def prohibited_prefix_problems(skills_root: Path) -> list[str]:
    """Return every prohibited-prefix problem under a skills tree.

    Parameters
    ----------
    skills_root : pathlib.Path
        Root directory containing the skill directories to inspect.

    Returns
    -------
    list[str]
        One ``relative-path:line: message`` diagnostic per
        ``/mnt/skills/`` occurrence, or an empty list when none is found.
    """
    return _all_problems(skills_root, _prohibited_problems)


def missing_bundled_problems(skills_root: Path) -> list[str]:
    """Return every missing bundled-reference problem under a skills tree.

    Parameters
    ----------
    skills_root : pathlib.Path
        Root directory containing the skill directories and Markdown files.

    Returns
    -------
    list[str]
        One diagnostic of the form
        ``relative-path:line: reference resolves to missing target`` per
        unresolved bundled reference, or an empty list when all resolve.
    """
    return _all_problems(skills_root, _bundled_problems)
