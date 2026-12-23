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
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Callable

ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ROOT / "skills"
PROHIBITED_PREFIX = "/mnt/skills/"
_BUNDLED_PREFIXES = ("references/", "assets/", "scripts/", "templates/")
_FENCE = re.compile(r"^\s*(?P<fence>`{3,}|~{3,})(?P<rest>.*)$")
_BLOCKQUOTE_MARKER = re.compile(r" {0,3}> ?")
_MARKDOWN_LINK_START = re.compile(r"!?\[[^\]]*\]\(")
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


def _strip_blockquotes(line: str, limit: int | None = None) -> tuple[str, int]:
    """Return a line without leading blockquote markers and the depth."""
    depth = 0
    while limit is None or depth < limit:
        match = _BLOCKQUOTE_MARKER.match(line)
        if match is None:
            break
        line = line[match.end() :]
        depth += 1
    return line, depth


def _fence_closes(candidate: str, fence_char: str, fence_length: int) -> bool:
    """Return whether a candidate line closes the active fence."""
    match = _FENCE.match(candidate)
    if match is None:
        return False
    fence = match.group("fence")
    rest = match.group("rest").strip()
    return fence[0] == fence_char and len(fence) >= fence_length and not rest


def _next_fence_state(
    line: str,
    fence: tuple[str, int, int],
) -> tuple[str, int, int] | None:
    """Return the fence state after a line inside an open fence."""
    candidate, depth = _strip_blockquotes(line, fence[2])
    if depth < fence[2]:
        return None
    if depth == fence[2] and _fence_closes(candidate, fence[0], fence[1]):
        return None
    return fence


def _prose_lines(lines: list[str]) -> list[tuple[int, str]]:
    """Return non-fenced lines with their one-based line numbers."""
    prose: list[tuple[int, str]] = []
    fence: tuple[str, int, int] | None = None
    for number, line in enumerate(lines, 1):
        if fence is not None:
            fence = _next_fence_state(line, fence)
            continue
        stripped, depth = _strip_blockquotes(line)
        match = _FENCE.match(stripped)
        if match is None:
            prose.append((number, stripped))
            continue
        fence_text = match.group("fence")
        fence = (fence_text[0], len(fence_text), depth)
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


def _find_angle_destination_end(line: str, start: int) -> int:
    """Return the index of the closing > for an angle destination."""
    position = start
    while position < len(line):
        char = line[position]
        if char == "\\" and position + 1 < len(line):
            position += 2
            continue
        if char == "<":
            return -1
        if char == ">":
            return position
        position += 1
    return -1


def _bare_destination_step(line: str, position: int, depth: int) -> tuple[int, int]:
    """Return the next position and parenthesis depth within a destination."""
    char = line[position]
    if char == "\\" and position + 1 < len(line):
        return position + 2, depth
    if char.isspace() or ord(char) < 0x20:
        return -1, depth
    if char == "(":
        return position + 1, depth + 1
    if char == ")":
        return (position + 1, depth - 1) if depth else (-1, depth)
    return position + 1, depth


def _find_bare_destination_end(line: str, start: int) -> int:
    """Return the end of a balanced bare link destination, or -1."""
    depth = 0
    position = start
    while position < len(line):
        next_position, depth = _bare_destination_step(line, position, depth)
        if next_position == -1:
            return -1 if depth != 0 else position
        position = next_position
    return -1 if depth != 0 else position


def _find_title_end(line: str, start: int) -> int:
    """Return the end of a quoted or parenthesized link title, or -1."""
    opener = line[start]
    if opener not in {'"', "'", "("}:
        return -1
    closer = ")" if opener == "(" else opener
    position = start + 1
    while position < len(line):
        char = line[position]
        if char == "\\" and position + 1 < len(line):
            position += 2
            continue
        if opener == "(" and char == "(":
            return -1
        if char == closer:
            return position + 1
        position += 1
    return -1


def _skip_whitespace(line: str, position: int) -> int:
    """Return the next non-whitespace position in a line."""
    while position < len(line) and line[position].isspace():
        position += 1
    return position


def _parse_link_destination(line: str, start: int) -> tuple[str, int] | None:
    """Return a link destination with the position after it, if valid."""
    position = _skip_whitespace(line, start)
    if position >= len(line):
        return None
    if line[position] == "<":
        end = _find_angle_destination_end(line, position + 1)
        if end == -1:
            return None
        return _normalise_destination(line[position : end + 1]), end + 1
    end = _find_bare_destination_end(line, position)
    if end <= position:
        return None
    return _normalise_destination(line[position:end]), end


def _after_optional_title(line: str, start: int) -> int | None:
    """Return the position after a closing parenthesis following a title."""
    position = _skip_whitespace(line, start)
    if position < len(line) and line[position] == ")":
        return position + 1
    if position == start or position >= len(line):
        return None
    end = _find_title_end(line, position)
    if end == -1:
        return None
    position = _skip_whitespace(line, end)
    if position < len(line) and line[position] == ")":
        return position + 1
    return None


def _parse_markdown_link(line: str, start: int) -> tuple[str, int] | None:
    """Return a decoded link destination and next position, if valid."""
    parsed = _parse_link_destination(line, start)
    if parsed is None:
        return None
    destination, position = parsed
    end = _after_optional_title(line, position)
    if end is None:
        return None
    return destination, end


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


def _code_span_at(line: str, position: int) -> tuple[str | None, int]:
    """Return a code-span token and next position when a span opens here."""
    if line[position] != "`" or _is_escaped(line, position):
        return None, position
    run_end = position
    while run_end < len(line) and line[run_end] == "`":
        run_end += 1
    closing = _find_closing_backticks(line, run_end, run_end - position)
    if closing == -1:
        return None, run_end
    return line[run_end:closing], closing + (run_end - position)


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
        token, next_position = _code_span_at(line, position)
        if next_position != position:
            if token is not None:
                inline.append(token)
            position = next_position
            continue
        match = _MARKDOWN_LINK_START.match(line, position)
        if match is not None:
            parsed = _parse_markdown_link(line, match.end())
            if parsed is not None:
                destination, next_position = parsed
                destinations.append(destination)
                position = next_position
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


@pytest.fixture
def missing_report(tmp_path: Path) -> Callable[..., list[str]]:
    """Return a factory that reports problems for a fixture skill tree."""

    def report(
        *,
        markdown: str | None = None,
        prepare: Callable[[Path], None] | None = None,
    ) -> list[str]:
        """Write a fixture skill tree and return its reference problems."""
        skills_root = tmp_path / "skills"
        skill = _materialise_skill(skills_root)
        if prepare is not None:
            prepare(skills_root)
        if markdown is not None:
            _write(skill / "SKILL.md", markdown)
        return _missing_bundled_problems(skills_root)

    return report


def _report_expected(report: str, line: int = 1) -> str:
    """Return the expected diagnostic for one missing reference."""
    missing = report if report.endswith(".md") else f"{report}.md"
    return (
        f"first-skill/SKILL.md:{line}: {report} resolves to missing "
        f"first-skill/{missing}"
    )


def _remove_companion_notes(skills_root: Path) -> None:
    """Remove the companion reference while keeping its manifest valid."""
    _write(skills_root / "companion/SKILL.md", "# Companion\n")
    (skills_root / "companion/references/notes.md").unlink()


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


def test_a_missing_local_reference_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """An inline references/ path that does not exist is reported."""
    report = missing_report(
        markdown="Read `references/absent.md`.\n",
    )

    assert report == [_report_expected("references/absent.md")], (
        "missing local reference was not reported"
    )


def test_a_missing_companion_skill_reference_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """An inline ../ path into a companion skill must resolve inside skills/."""
    report = missing_report(
        markdown="Read `../companion/references/notes.md`.\n",
        prepare=_remove_companion_notes,
    )

    assert report == [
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
    missing_report: Callable[..., list[str]], markdown: str
) -> None:
    """A qualified Markdown link to a missing bundled file is reported."""
    report = missing_report(markdown=markdown)

    assert report == [_report_expected("references/absent.md")], (
        "missing Markdown link destination was not reported"
    )


def _add_parenthesised_target(skills_root: Path) -> None:
    """Create a bundled guide whose name contains parentheses."""
    _write(skills_root / "first-skill/references/guide(v2).md", "# Guide\n")


def test_markdown_link_destinations_handle_parentheses(
    missing_report: Callable[..., list[str]],
) -> None:
    """Balanced and escaped parentheses resolve to the named target."""
    report = missing_report(
        markdown=(
            "See [balanced](references/guide(v2).md), "
            "[escaped](references/guide\\(v2\\).md), "
            "[missing](references/absent(v2).md), and "
            "[missing escaped](references/absent\\(v2\\).md).\n"
        ),
        prepare=_add_parenthesised_target,
    )

    expected = _report_expected("references/absent(v2).md")
    assert report == [expected, expected], (
        "parenthesised link destinations were not resolved correctly"
    )


@pytest.mark.parametrize(
    ("markdown", "message"),
    [
        (
            "Read [`references/absent-label.md`](../companion/references/notes.md).\n",
            "link label was treated as a separate path",
        ),
        (
            "Example: `[guide](references/absent.md)`.\n",
            "inline code example was treated as a Markdown link",
        ),
    ],
    ids=["link-label", "inline-code-example"],
)
def test_excluded_markdown_constructs_do_not_report_missing(
    missing_report: Callable[..., list[str]], markdown: str, message: str
) -> None:
    """Labels and inline examples do not yield false positives."""
    report = missing_report(markdown=markdown)

    assert report == [], message


def _add_decoded_targets(skills_root: Path) -> None:
    """Create files named with literal ampersand and semicolon text."""
    references = skills_root / "first-skill/references"
    _write(references / "guide&notes.md", "# Notes\n")
    _write(references / "guide&notit;.md", "# Literal\n")


def test_markdown_destinations_decode_references_and_escapes(
    missing_report: Callable[..., list[str]],
) -> None:
    """Markdown character references and escapes resolve to the named file."""
    report = missing_report(
        markdown=(
            "Read [entity](<references/guide&amp;notes.md>), "
            "[escaped](references/guide\\&notes.md), and "
            "[literal](references/guide&notit;.md).\n"
        ),
        prepare=_add_decoded_targets,
    )

    assert report == [], "decoded Markdown destination was reported as missing"


def test_an_escaped_backtick_does_not_open_a_code_span(
    missing_report: Callable[..., list[str]],
) -> None:
    """An escaped backtick leaves the following link in the reference scan."""
    report = missing_report(
        markdown="Example: \\` [guide](references/absent.md) and `literal`.\n",
    )

    assert report == [_report_expected("references/absent.md")], (
        "link after an escaped backtick was not reported"
    )


def test_a_closing_backtick_run_must_match_the_opening_length(
    missing_report: Callable[..., list[str]],
) -> None:
    """A longer backtick run does not close a shorter code span."""
    report = missing_report(
        markdown="Example: ``code ``` sample`` [guide](references/absent.md) `tail`.\n",
    )

    assert report == [_report_expected("references/absent.md")], (
        "link after a mismatched backtick run was not reported"
    )


def test_reference_style_link_destination_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """A qualified reference-style link definition is checked."""
    report = missing_report(
        markdown="See [the guide][guide].\n\n[guide]: references/absent.md\n",
    )

    assert report == [_report_expected("references/absent.md", line=3)], (
        "missing reference-style link destination was not reported"
    )


def test_reference_like_prose_still_scans_inline_links(
    missing_report: Callable[..., list[str]],
) -> None:
    """Trailing prose makes a reference-like line a paragraph, not a definition."""
    report = missing_report(
        markdown="[note]: references/guide.md and [guide](references/absent.md).\n",
    )

    assert report == [_report_expected("references/absent.md")], (
        "inline link after reference-like prose was not reported"
    )


def test_reference_title_with_escaped_quote_is_checked(
    missing_report: Callable[..., list[str]],
) -> None:
    """A reference definition title may contain an escaped quote."""
    report = missing_report(
        markdown='[guide]: references/absent.md "a \\"quoted\\" title"\n',
    )

    assert report == [_report_expected("references/absent.md")], (
        "reference definition with escaped title quote was not reported"
    )


def test_footnote_content_is_scanned_for_references(
    missing_report: Callable[..., list[str]],
) -> None:
    """A footnote body is not mistaken for a reference definition."""
    report = missing_report(
        markdown="A note.[^1]\n\n[^1]: Read [guide](references/absent.md).\n",
    )

    assert report == [_report_expected("references/absent.md", line=3)], (
        "link inside a footnote was not reported"
    )


def test_a_missing_bundled_asset_reference_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """An explicitly bundled path outside references/ is checked."""
    report = missing_report(
        markdown="Read the bundled `assets/template.md`.\n",
    )

    assert report == [_report_expected("assets/template.md")], (
        "missing bundled asset reference was not reported"
    )


def test_markdown_links_resolve_from_their_source_document(
    missing_report: Callable[..., list[str]],
) -> None:
    """A Markdown link resolves from the document that contains it."""
    assert missing_report() == [], "valid Markdown link was reported as missing"


def test_scanning_resumes_after_a_bare_closing_fence(
    missing_report: Callable[..., list[str]],
) -> None:
    """A bare fence closes an example, while an info string stays content."""
    report = missing_report(
        markdown=(
            "# First\n\n"
            "```markdown\n"
            "Read `references/missing-example.md`.\n"
            "```python\n"
            "Read `references/missing-info-line-example.md`.\n"
            "```\n"
            "Read `references/missing-after.md`.\n"
        ),
    )

    assert report == [_report_expected("references/missing-after.md", line=8)], (
        "reference after the closing fence was not reported"
    )


def test_quoted_fenced_examples_are_excluded(
    missing_report: Callable[..., list[str]],
) -> None:
    """Fences inside block quotes are excluded and scanning resumes."""
    report = missing_report(
        markdown=(
            "# First\n\n"
            "> ```markdown\n"
            "> Read `references/missing-quoted-example.md`.\n"
            "> ```\n"
            "> Read `references/missing-quoted-prose.md`.\n"
            "Read `references/missing-after-quote.md`.\n"
        ),
    )

    assert report == [
        _report_expected("references/missing-quoted-prose.md", line=6),
        _report_expected("references/missing-after-quote.md", line=7),
    ], "quoted fenced example was not excluded or scanning did not resume"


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
