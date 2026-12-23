"""Scan skill Markdown for prohibited and missing bundled references.

Inline ``references/``, ``assets/``, ``scripts/`` or ``templates/`` paths are
relative to the owning skill directory. Qualified Markdown destinations and
``../`` paths resolve from their source document, and companion-skill paths
must stay inside ``skills/``. No skill may use the ``/mnt/skills/`` prefix.
"""

from __future__ import annotations

import html
import html.entities
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

PROHIBITED_PREFIX = "/mnt/skills/"
_CONTROL_CHAR_LIMIT = 0x20
_BUNDLED_PREFIXES = ("references/", "assets/", "scripts/", "templates/")
_FENCE = re.compile(r"^\s*(?P<fence>`{3,}|~{3,})(?P<rest>.*)$")
_BLOCKQUOTE_MARKER = re.compile(r" {0,3}> ?")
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
) -> tuple[tuple[str, int, int] | None, bool]:
    """Return updated fence state and whether to reprocess the line."""
    candidate, depth = _strip_blockquotes(line, fence[2])
    if depth < fence[2]:
        return None, True
    if depth == fence[2] and _fence_closes(candidate, fence[0], fence[1]):
        return None, False
    return fence, False


def _prose_lines(lines: list[str]) -> list[tuple[int, str]]:
    """Return non-fenced lines with their one-based line numbers."""
    prose: list[tuple[int, str]] = []
    fence: tuple[str, int, int] | None = None
    for number, line in enumerate(lines, 1):
        if fence is not None:
            fence, reprocess = _next_fence_state(line, fence)
            if not reprocess:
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
        if char == "\\":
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
    if char == "\\":
        return position + 2, depth
    if char.isspace() or ord(char) < _CONTROL_CHAR_LIMIT:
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
        if char == "\\":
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
    if line.startswith(")", position):
        return position + 1
    if position == start or position >= len(line):
        return None
    end = _find_title_end(line, position)
    if end == -1:
        return None
    position = _skip_whitespace(line, end)
    if line.startswith(")", position):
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


def _label_step(line: str, position: int) -> tuple[int, int]:
    """Return the next position and bracket-depth change within a label."""
    _, next_position = _code_span_at(line, position)
    if next_position != position:
        return next_position, 0
    char = line[position]
    if char == "\\" and position + 1 < len(line):
        return position + 2, 0
    if char == "[":
        return position + 1, 1
    if char == "]":
        return position + 1, -1
    return position + 1, 0


def _closing_label_position(line: str, start: int) -> int:
    """Return the position of the closing bracket for a link label, or -1."""
    depth = 1
    position = start
    while position < len(line):
        position, change = _label_step(line, position)
        depth += change
        if depth == 0:
            return position - 1
    return -1


def _link_destination_at(line: str, position: int) -> tuple[str, int] | None:
    """Return a Markdown link destination and next position when one starts."""
    start = position + 1 if line[position] == "!" else position
    if start >= len(line) or line[start] != "[":
        return None
    closing = _closing_label_position(line, start + 1)
    if closing == -1 or not line.startswith("(", closing + 1):
        return None
    return _parse_markdown_link(line, closing + 2)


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
        parsed = _link_destination_at(line, position)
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


def prohibited_prefix_problems(skills_root: Path) -> list[str]:
    """Return every prohibited-prefix problem under a skills tree."""
    problems: list[str] = []
    for source in sorted(skills_root.rglob("*.md")):
        problems.extend(_prohibited_problems(source, skills_root))
    return problems


def missing_bundled_problems(skills_root: Path) -> list[str]:
    """Return every missing bundled-reference problem under a skills tree."""
    problems: list[str] = []
    for source in sorted(skills_root.rglob("*.md")):
        problems.extend(_bundled_problems(source, skills_root))
    return problems
