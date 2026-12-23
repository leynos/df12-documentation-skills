"""Extract bundled-reference candidates from Markdown prose blocks.

Markdown link destinations are decoded and percent-decoded; inline code paths
remain literal. Link labels may contain nested links, code spans, and escaped
brackets, and link destinations may contain balanced parentheses.
"""

from __future__ import annotations

import re
import urllib.parse
from typing import NamedTuple

from skill_markdown_destinations import normalize_destination, parse_markdown_link

_TAB_WIDTH = 4
_BACKTICK = "`"
_LINK_LABEL_START = re.compile(r"!?\[")
_LABEL_DELTAS = {"[": 1, "]": -1}
_REFERENCE_DEFINITION = re.compile(
    r"^\s{0,3}\[(?!\^)(?:[^\\\]\n]|\\.)+\]:\s*(?P<destination><[^>\n]+>|\S+)"
    r"""(?:\s+(?:"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|\((?:[^()\\\n]|\\.)*\)))?\s*$"""
)


class MarkdownReference(NamedTuple):
    """One bundled-reference candidate extracted from Markdown text."""

    reference: str
    path: str
    offset: int
    is_link: bool


def _link_path(destination: str) -> str:
    """Return the percent-decoded link path before any literal fragment."""
    path_part = destination.split("#", 1)[0]
    return urllib.parse.unquote(path_part)


def _is_escaped(line: str, position: int) -> bool:
    """Return whether the character at a position is backslash-escaped."""
    backslashes = 0
    index = position - 1
    while index >= 0 and line[index] == "\\":
        backslashes += 1
        index -= 1
    return backslashes % 2 == 1


def _backtick_run_end(line: str, start: int, end: int) -> int:
    """Return the end of a run of backticks starting at a position."""
    position = start
    while position < end and line[position] == _BACKTICK:
        position += 1
    return position


def _find_closing_backticks(line: str, start: int, length: int, end: int) -> int:
    """Return the next backtick run of exactly the opening run's length."""
    position = line.find(_BACKTICK, start, end)
    while position != -1:
        run_end = _backtick_run_end(line, position, end)
        if run_end - position == length:
            return position
        position = line.find(_BACKTICK, run_end, end)
    return -1


def _normalize_code_span(token: str) -> str:
    """Return code-span content with CommonMark line-break normalization."""
    normalized = token.replace("\n", " ")
    if not normalized.strip():
        return normalized
    if normalized.startswith(" ") and normalized.endswith(" "):
        return normalized[1:-1]
    return normalized


def _code_span_at(
    line: str,
    position: int,
    end: int,
) -> tuple[str | None, int]:
    """Return a code-span token and next position when a span opens here."""
    if position >= end:
        return None, position
    if line[position] != _BACKTICK or _is_escaped(line, position):
        return None, position
    run_end = _backtick_run_end(line, position, end)
    closing = _find_closing_backticks(line, run_end, run_end - position, end)
    if closing == -1:
        return None, run_end
    return (
        _normalize_code_span(line[run_end:closing]),
        closing + (run_end - position),
    )


def _label_step(line: str, position: int, end: int) -> tuple[int, int]:
    """Return the next position and bracket-depth change within a label."""
    _, next_position = _code_span_at(line, position, end)
    if next_position != position:
        return next_position, 0
    char = line[position]
    if char == "\\":
        return position + 2, 0
    delta = _LABEL_DELTAS.get(char)
    if delta is not None:
        return position + 1, delta
    return position + 1, 0


def _closing_label_position(line: str, start: int, end: int) -> int:
    """Return the position of the closing bracket for a link label, or -1."""
    depth = 1
    position = start
    while position < end:
        position, change = _label_step(line, position, end)
        depth += change
        if depth == 0:
            return position - 1
    return -1


def _link_label_bounds(
    line: str,
    position: int,
    end: int,
) -> tuple[int, int] | None:
    """Return the label start and closing bracket positions for a link."""
    if position >= end or _is_escaped(line, position):
        return None
    start_match = _LINK_LABEL_START.match(line, position, end)
    if start_match is None:
        return None
    start = start_match.end() - 1
    if _is_escaped(line, start):
        return None
    closing = _closing_label_position(line, start + 1, end)
    if closing == -1 or not line.startswith("(", closing + 1):
        return None
    return start + 1, closing


def _link_destination_at(
    line: str,
    position: int,
    end: int,
) -> tuple[str, int, int, int, int] | None:
    """Return destination, end, offset, and label range when a link starts."""
    bounds = _link_label_bounds(line, position, end)
    if bounds is None:
        return None
    label_start, closing = bounds
    parsed = parse_markdown_link(line, closing + 2)
    if parsed is None:
        return None
    destination, next_position, destination_offset = parsed
    return destination, next_position, destination_offset, label_start, closing


def _record_link(
    line: str,
    destinations: list[tuple[str, int]],
    parsed: tuple[str, int, int, int, int],
) -> int:
    """Record a link and any nested destinations, returning the next position."""
    destination, next_position, offset, label_start, label_end = parsed
    nested, _ = _scan_inline(line, label_start, label_end)
    destinations.extend(nested)
    destinations.append((destination, offset))
    return next_position


def _scan_inline(
    line: str,
    start: int,
    end: int,
) -> tuple[list[tuple[str, int]], list[tuple[str, int]]]:
    """Return link destinations and inline code tokens with their offsets."""
    destinations: list[tuple[str, int]] = []
    inline: list[tuple[str, int]] = []
    position = start
    while position < end:
        token, next_position = _code_span_at(line, position, end)
        if next_position != position:
            if token is not None:
                inline.append((token, position))
            position = next_position
            continue
        parsed = _link_destination_at(line, position, end)
        if parsed is not None:
            position = _record_link(line, destinations, parsed)
            continue
        position += 1
    return destinations, inline


def references_in_block(text: str) -> list[MarkdownReference]:
    """Return link and inline-code references found in one prose block.

    Parameters
    ----------
    text : str
        One joined prose paragraph block.

    Returns
    -------
    list[MarkdownReference]
        Candidates in source order. Link paths are percent-decoded after the
        fragment is split; inline code paths stay literal.
    """
    definition = _REFERENCE_DEFINITION.match(text)
    if definition is not None:
        destination = normalize_destination(definition.group("destination"))
        return [
            MarkdownReference(
                reference=destination,
                path=_link_path(destination),
                offset=0,
                is_link=True,
            )
        ]
    destinations, inline = _scan_inline(text, 0, len(text))
    references = [
        MarkdownReference(
            reference=destination,
            path=_link_path(destination),
            offset=offset,
            is_link=True,
        )
        for destination, offset in destinations
    ]
    references.extend(
        MarkdownReference(
            reference=token,
            path=token,
            offset=offset,
            is_link=False,
        )
        for token, offset in inline
    )
    references.sort(key=lambda reference: reference.offset)
    return references
