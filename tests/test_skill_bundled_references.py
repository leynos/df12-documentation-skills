"""Contract: bundled skill references resolve to shipped files.

Skills ship guidance in Markdown beside their ``SKILL.md`` manifests. An inline
``references/``, ``assets/``, ``scripts/`` or ``templates/`` path is relative
to the owning skill directory, while a ``../`` path and every qualified
Markdown link destination resolve from their source document. Companion-skill
paths must stay inside ``skills/``. No skill may use the installation-specific
``/mnt/skills/`` prefix.
"""

from __future__ import annotations

import html
import html.entities
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ROOT / "skills"
PROHIBITED_PREFIX = "/mnt/skills/"
_BUNDLED_PREFIXES = ("references/", "assets/", "scripts/", "templates/")
_FENCE = re.compile(r"^\s*(?P<fence>`{3,}|~{3,})(?P<rest>.*)$")
_MARKDOWN_LINK = re.compile(
    r"!?\[[^\]]*\]\((?P<destination><[^>\n]+>|[^)\s]+)(?:\s+[^)]*)?\)"
)
_REFERENCE_DEFINITION = re.compile(
    r"^\s{0,3}\[(?!\^)[^\]]+\]:\s*(?P<destination><[^>\n]+>|\S+)"
    r"""(?:\s+(?:"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|\((?:[^()\\\n]|\\.)*\)))?\s*$"""
)
_URL_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_MARKDOWN_ESCAPE_OR_ENTITY = re.compile(
    r"""\\(?P<escaped>[!"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~])"""
    r"|&(?P<entity>#x[0-9A-Fa-f]+|#[0-9]+|[A-Za-z][A-Za-z0-9]+);"
)
_EXTERNAL_REFERENCES = frozenset({
    (
        "tech-design-doc/references/architecture-contract.md",
        "references/execplan-template.md",
    ),
})


def _is_bundled_reference(reference: str) -> bool:
    """Return whether a token explicitly names a bundled skill file."""
    if _URL_SCHEME.match(reference):
        return False
    return (
        reference.startswith((*_BUNDLED_PREFIXES, "../", "./"))
        or reference == "SKILL.md"
        or reference.endswith("/SKILL.md")
    )


def _prose_lines(lines: list[str]) -> list[tuple[int, str]]:
    """Return non-fenced lines with their one-based line numbers."""
    prose: list[tuple[int, str]] = []
    fence_char = ""
    fence_length = 0
    for number, line in enumerate(lines, 1):
        match = _FENCE.match(line)
        if match is not None:
            fence = match.group("fence")
            if not fence_char:
                fence_char = fence[0]
                fence_length = len(fence)
                continue
            closes = (
                fence[0] == fence_char
                and len(fence) >= fence_length
                and not match.group("rest").strip()
            )
            if closes:
                fence_char = ""
                fence_length = 0
                continue
        if not fence_char:
            prose.append((number, line))
    return prose


def _decode_markdown_destination(destination: str) -> str:
    """Decode Markdown character references and escapes in a link destination."""

    def decode(match: re.Match[str]) -> str:
        """Return the decoded text for one escape or entity."""
        escaped = match.group("escaped")
        if escaped is not None:
            return escaped
        entity = match.group("entity")
        if entity.startswith("#"):
            return html.unescape(f"&{entity};")
        return html.entities.html5.get(f"{entity};", match.group(0))

    return _MARKDOWN_ESCAPE_OR_ENTITY.sub(decode, destination)


def _normalise_destination(destination: str) -> str:
    """Return a destination without angle brackets and with Markdown decoded."""
    if destination.startswith("<") and destination.endswith(">"):
        destination = destination[1:-1]
    return _decode_markdown_destination(destination)


def _is_escaped(line: str, position: int) -> bool:
    """Return whether the character at a position is backslash-escaped."""
    backslashes = 0
    index = position - 1
    while index >= 0 and line[index] == "\\":
        backslashes += 1
        index -= 1
    return backslashes % 2 == 1


def _find_closing_backticks(line: str, start: int, length: int) -> int:
    """Return the next backtick run of exactly the opening run's length."""
    position = line.find("`", start)
    while position != -1:
        run_end = position
        while run_end < len(line) and line[run_end] == "`":
            run_end += 1
        if run_end - position == length:
            return position
        position = line.find("`", run_end)
    return -1


def _line_references(line: str) -> tuple[list[str], list[str]]:
    """Return Markdown link destinations and non-link inline code tokens."""
    definition = _REFERENCE_DEFINITION.match(line)
    if definition is not None:
        destination = definition.group("destination")
        return [_normalise_destination(destination)], []
    destinations: list[str] = []
    inline: list[str] = []
    position = 0
    while position < len(line):
        if line[position] == "`" and not _is_escaped(line, position):
            run_end = position
            while run_end < len(line) and line[run_end] == "`":
                run_end += 1
            closing = _find_closing_backticks(line, run_end, run_end - position)
            if closing == -1:
                position = run_end
                continue
            inline.append(line[run_end:closing])
            position = closing + (run_end - position)
            continue
        match = _MARKDOWN_LINK.match(line, position)
        if match is not None:
            destinations.append(_normalise_destination(match.group("destination")))
            position = match.end()
            continue
        position += 1
    return destinations, inline


def _skill_root_for(source: Path, skills_root: Path) -> Path:
    """Return the owning skill directory for a Markdown source."""
    return skills_root / source.relative_to(skills_root).parts[0]


def _inline_base(reference: str, source: Path, skill_root: Path) -> Path:
    """Return the base directory for an inline-code path reference."""
    if reference.startswith(_BUNDLED_PREFIXES) or reference == "SKILL.md":
        return skill_root
    return source.parent


def _resolved_target(
    reference: str,
    base: Path,
    skills_root: Path,
) -> Path | None:
    """Resolve a bundled reference, or return None when it is external."""
    if not _is_bundled_reference(reference):
        return None
    path_part = reference.split("#", 1)[0]
    target = (base / path_part).resolve()
    if not target.is_relative_to(skills_root.resolve()):
        return None
    return target


def _missing_target(reference: str, base: Path, skills_root: Path) -> str | None:
    """Return the skill-relative missing target for a bundled reference."""
    target = _resolved_target(reference, base, skills_root)
    if target is None or target.is_file():
        return None
    return target.relative_to(skills_root.resolve()).as_posix()


def _line_candidates(
    line: str,
    source: Path,
    skill_root: Path,
) -> list[tuple[str, Path]]:
    """Return qualified bundled references on a line with their base paths."""
    destinations, inline = _line_references(line)
    candidates = [
        (reference, source.parent)
        for reference in destinations
        if _is_bundled_reference(reference)
    ]
    candidates.extend(
        (reference, _inline_base(reference, source, skill_root))
        for reference in inline
        if _is_bundled_reference(reference)
    )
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
    for number, line in _prose_lines(lines):
        for reference, base in _line_candidates(line, source, skill_root):
            if (relative, reference) in _EXTERNAL_REFERENCES:
                continue
            missing = _missing_target(reference, base, skills_root)
            if missing is not None:
                problems.append(
                    f"{relative}:{number}: {reference} resolves to missing {missing}"
                )
    return problems


def _prohibited_prefix_problems(skills_root: Path) -> list[str]:
    """Return every prohibited-prefix problem under a skills tree."""
    problems: list[str] = []
    for source in sorted(skills_root.rglob("*.md")):
        problems.extend(_prohibited_problems(source, skills_root))
    return problems


def _missing_bundled_problems(skills_root: Path) -> list[str]:
    """Return every missing bundled-reference problem under a skills tree."""
    problems: list[str] = []
    for source in sorted(skills_root.rglob("*.md")):
        problems.extend(_bundled_problems(source, skills_root))
    return problems


def _write(path: Path, text: str) -> None:
    """Create parent directories and write UTF-8 text to a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _materialise_skill(skills_root: Path) -> Path:
    """Write a valid skill tree with local and companion references."""
    skill = skills_root / "first-skill"
    companion = skills_root / "companion"
    _write(skill / "SKILL.md", "# First\n\nRead `references/guide.md`.\n")
    _write(
        skill / "references/guide.md",
        "# Guide\n\nRead `../SKILL.md` and "
        "[the guide](../references/guide.md#guide).\n",
    )
    _write(companion / "SKILL.md", "# Companion\n\nRead `references/notes.md`.\n")
    _write(companion / "references/notes.md", "# Notes\n")
    return skill


def test_no_skill_uses_the_installation_specific_prefix() -> None:
    """No shipped skill Markdown refers to the /mnt/skills/ prefix."""
    assert _prohibited_prefix_problems(SKILLS_ROOT) == [], (
        "shipped skills use the prohibited prefix"
    )


def test_every_bundled_reference_resolves_to_a_shipped_file() -> None:
    """Every bundled reference under skills/ names an existing file."""
    assert _missing_bundled_problems(SKILLS_ROOT) == [], (
        "shipped skills contain a missing bundled reference"
    )


def test_the_fixture_tree_satisfies_the_contract(tmp_path: Path) -> None:
    """A complete skill fixture has no prohibited or missing reference."""
    skills_root = tmp_path / "skills"
    _materialise_skill(skills_root)

    assert _prohibited_prefix_problems(skills_root) == [], (
        "fixture uses the prohibited prefix"
    )
    assert _missing_bundled_problems(skills_root) == [], (
        "fixture contains a missing bundled reference"
    )


def test_a_missing_local_reference_is_reported(tmp_path: Path) -> None:
    """An inline references/ path that does not exist is reported."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(skill / "SKILL.md", "Read `references/absent.md`.\n")

    assert _missing_bundled_problems(skills_root) == [
        (
            "first-skill/SKILL.md:1: references/absent.md resolves to missing "
            "first-skill/references/absent.md"
        )
    ], "missing local reference was not reported"


def test_a_missing_companion_skill_reference_is_reported(tmp_path: Path) -> None:
    """An inline ../ path into a companion skill must resolve inside skills/."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(skill / "SKILL.md", "Read `../companion/references/notes.md`.\n")
    _write(skills_root / "companion/SKILL.md", "# Companion\n")
    (skills_root / "companion/references/notes.md").unlink()

    assert _missing_bundled_problems(skills_root) == [
        (
            "first-skill/SKILL.md:1: ../companion/references/notes.md resolves to "
            "missing companion/references/notes.md"
        )
    ], "missing companion-skill reference was not reported"


@pytest.mark.parametrize(
    "markdown",
    [
        "See [the guide](references/absent.md).\n",
        "See [the guide](<references/absent.md>).\n",
    ],
    ids=["plain", "angle-bracketed"],
)
def test_a_missing_markdown_link_destination_is_reported(
    tmp_path: Path, markdown: str
) -> None:
    """A qualified Markdown link to a missing bundled file is reported."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(skill / "SKILL.md", markdown)

    assert _missing_bundled_problems(skills_root) == [
        (
            "first-skill/SKILL.md:1: references/absent.md resolves to missing "
            "first-skill/references/absent.md"
        )
    ], "missing Markdown link destination was not reported"


def test_markdown_link_labels_are_not_treated_as_paths(tmp_path: Path) -> None:
    """Code spans inside link labels are not resolved as separate paths."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "Read [`references/absent-label.md`](../companion/references/notes.md).\n",
    )

    assert _missing_bundled_problems(skills_root) == [], (
        "link label was treated as a separate path"
    )


def test_inline_code_examples_are_not_treated_as_links(tmp_path: Path) -> None:
    """Link-shaped text inside an inline code span is not a real link."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "Example: `[guide](references/absent.md)`.\n",
    )

    assert _missing_bundled_problems(skills_root) == [], (
        "inline code example was treated as a Markdown link"
    )


def test_an_escaped_backtick_does_not_open_a_code_span(tmp_path: Path) -> None:
    """An escaped backtick leaves the following link in the reference scan."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "Example: \\` [guide](references/absent.md) and `literal`.\n",
    )

    assert _missing_bundled_problems(skills_root) == [
        (
            "first-skill/SKILL.md:1: references/absent.md resolves to missing "
            "first-skill/references/absent.md"
        )
    ], "link after an escaped backtick was not reported"


def test_a_closing_backtick_run_must_match_the_opening_length(
    tmp_path: Path,
) -> None:
    """A longer backtick run does not close a shorter code span."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "Example: ``code ``` sample`` [guide](references/absent.md) `tail`.\n",
    )

    assert _missing_bundled_problems(skills_root) == [
        (
            "first-skill/SKILL.md:1: references/absent.md resolves to missing "
            "first-skill/references/absent.md"
        )
    ], "link after a mismatched backtick run was not reported"


def test_reference_style_link_destination_is_reported(tmp_path: Path) -> None:
    """A qualified reference-style link definition is checked."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "See [the guide][guide].\n\n[guide]: references/absent.md\n",
    )

    assert _missing_bundled_problems(skills_root) == [
        (
            "first-skill/SKILL.md:3: references/absent.md resolves to missing "
            "first-skill/references/absent.md"
        )
    ], "missing reference-style link destination was not reported"


def test_reference_like_prose_still_scans_inline_links(tmp_path: Path) -> None:
    """Trailing prose makes a reference-like line a paragraph, not a definition."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "[note]: references/guide.md and [guide](references/absent.md).\n",
    )

    assert _missing_bundled_problems(skills_root) == [
        (
            "first-skill/SKILL.md:1: references/absent.md resolves to missing "
            "first-skill/references/absent.md"
        )
    ], "inline link after reference-like prose was not reported"


def test_reference_title_with_escaped_quote_is_checked(tmp_path: Path) -> None:
    """A reference definition title may contain an escaped quote."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        '[guide]: references/absent.md "a \\"quoted\\" title"\n',
    )

    assert _missing_bundled_problems(skills_root) == [
        (
            "first-skill/SKILL.md:1: references/absent.md resolves to missing "
            "first-skill/references/absent.md"
        )
    ], "reference definition with escaped title quote was not reported"


def test_footnote_content_is_scanned_for_references(tmp_path: Path) -> None:
    """A footnote body is not mistaken for a reference definition."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "A note.[^1]\n\n[^1]: Read [guide](references/absent.md).\n",
    )

    assert _missing_bundled_problems(skills_root) == [
        (
            "first-skill/SKILL.md:3: references/absent.md resolves to missing "
            "first-skill/references/absent.md"
        )
    ], "link inside a footnote was not reported"


def test_a_missing_bundled_asset_reference_is_reported(tmp_path: Path) -> None:
    """An explicitly bundled path outside references/ is checked."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "Read the bundled `assets/template.md`.\n",
    )

    assert _missing_bundled_problems(skills_root) == [
        (
            "first-skill/SKILL.md:1: assets/template.md resolves to missing "
            "first-skill/assets/template.md"
        )
    ], "missing bundled asset reference was not reported"


def test_markdown_links_resolve_from_their_source_document(tmp_path: Path) -> None:
    """A Markdown link resolves from the document that contains it."""
    skills_root = tmp_path / "skills"
    _materialise_skill(skills_root)

    assert _missing_bundled_problems(skills_root) == [], (
        "valid Markdown link was reported as missing"
    )


def test_markdown_destinations_decode_references_and_escapes(
    tmp_path: Path,
) -> None:
    """Markdown character references and escapes resolve to the named file."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(skill / "references/guide&notes.md", "# Notes\n")
    _write(skill / "references/guide&notit;.md", "# Literal\n")
    _write(
        skill / "SKILL.md",
        "Read [entity](<references/guide&amp;notes.md>), "
        "[escaped](references/guide\\&notes.md), and "
        "[literal](references/guide&notit;.md).\n",
    )

    assert _missing_bundled_problems(skills_root) == [], (
        "decoded Markdown destination was reported as missing"
    )


def test_scanning_resumes_after_a_bare_closing_fence(tmp_path: Path) -> None:
    """A bare fence closes an example, while an info string stays content."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "# First\n\n"
        "```markdown\n"
        "Read `references/missing-example.md`.\n"
        "```python\n"
        "Read `references/missing-info-line-example.md`.\n"
        "```\n"
        "Read `references/missing-after.md`.\n",
    )

    assert _missing_bundled_problems(skills_root) == [
        (
            "first-skill/SKILL.md:8: references/missing-after.md resolves to "
            "missing first-skill/references/missing-after.md"
        )
    ], "reference after the closing fence was not reported"


def test_a_prohibited_prefix_is_reported(tmp_path: Path) -> None:
    """An installation-specific /mnt/skills/ path is reported with its line."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "Read `/mnt/skills/user/first-skill/references/guide.md`.\n",
    )

    assert _prohibited_prefix_problems(skills_root) == [
        "first-skill/SKILL.md:1: uses prohibited path prefix /mnt/skills/"
    ], "prohibited prefix was not reported"


def test_examples_project_paths_urls_and_external_template_are_ignored(
    tmp_path: Path,
) -> None:
    """Examples and non-bundled paths do not fail the bundled reference check."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "# First\n\n"
        "```markdown\n"
        "Read `references/missing-example.md`.\n"
        "```\n\n"
        "````markdown\n"
        "```markdown\n"
        "Read `references/missing-nested-example.md`.\n"
        "```\n"
        "Read `references/still-nested-example.md`.\n"
        "````\n\n"
        "Project paths: `docs/output.md` and [guide](docs/output.md).\n"
        "Supporting doc: `../../../docs/absent.md`.\n"
        "External: [site](https://example.com/references/missing.md).\n"
        "Manifest: [manifest](https://example.com/SKILL.md).\n",
    )
    _write(
        skills_root / "tech-design-doc/references/architecture-contract.md",
        "Read the installed `execplans` skill and `references/execplan-template.md`.\n",
    )

    assert _missing_bundled_problems(skills_root) == [], (
        "excluded reference was reported as missing"
    )
