"""Extract bundled-reference candidates from Markdown prose blocks.

Markdown link destinations are decoded and percent-decoded; inline code paths
remain literal. Link labels may contain nested links, code spans, escaped
brackets and HTML tags, and link destinations may contain balanced parentheses.
"""

from __future__ import annotations

import re
import urllib.parse
from typing import NamedTuple

from skill_markdown_definitions import (
    _DEFINITION_HEAD,
    is_complete_definition,
    normalize_label,
)
from skill_markdown_destinations import normalize_destination, parse_markdown_link

_TAB_WIDTH = 4
_BACKTICK = "`"
_LINK_LABEL_START = re.compile(r"!?\[")
_LABEL_DELTAS = {"[": 1, "]": -1}
_HTML_SPACE = r"[ \t\n]"
_HTML_TAG_NAME = r"[A-Za-z][A-Za-z0-9-]*"
_HTML_ATTR_NAME = r"[A-Za-z_:][A-Za-z0-9_.:-]*"
_HTML_ATTR_VALUE = r"""(?:[^ \t\n"'=<>`]+|'[^']*'|"[^"]*")"""
_HTML_ATTRIBUTE = (
    rf"(?:{_HTML_SPACE}+{_HTML_ATTR_NAME}"
    rf"(?:{_HTML_SPACE}*={_HTML_SPACE}*{_HTML_ATTR_VALUE})?)"
)
_HTML_OPEN_TAG = rf"<{_HTML_TAG_NAME}{_HTML_ATTRIBUTE}*{_HTML_SPACE}*/?>"
_HTML_CLOSE_TAG = rf"</{_HTML_TAG_NAME}{_HTML_SPACE}*>"
_HTML_COMMENT = r"<!-->|<!--->|<!--(?:(?!-->).)*?-->"
_HTML_PI = r"<\?(?:(?!\?>).)*\?>"
_HTML_DECL = r"<![A-Za-z][^>]*>"
_HTML_CDATA = r"<!\[CDATA\[(?:(?!\]\]>).)*\]\]>"
_HTML_TAG = re.compile(
    rf"(?:{_HTML_OPEN_TAG}|{_HTML_CLOSE_TAG}|{_HTML_COMMENT}|{_HTML_PI}"
    rf"|{_HTML_DECL}|{_HTML_CDATA})",
    re.DOTALL,
)


class MarkdownReference(NamedTuple):
    """One bundled-reference candidate extracted from Markdown text."""

    reference: str
    path: str
    offset: int
    is_link: bool


class _InlineScan(NamedTuple):
    """Mutable scan state shared by inline construct helpers."""

    line: str
    end: int
    definitions: frozenset[str]
    destinations: list[tuple[str, int]]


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


def _html_tag_end(line: str, position: int, end: int) -> int:
    """Return the end of an HTML tag at a position, or the same position."""
    if position >= end:
        return position
    if line[position] != "<":
        return position
    if _is_escaped(line, position):
        return position
    match = _HTML_TAG.match(line, position, end)
    if match is None:
        return position
    return match.end()


def _label_step(line: str, position: int, end: int) -> tuple[int, int]:
    """Return the next position and bracket-depth change within a label."""
    _, next_position = _code_span_at(line, position, end)
    if next_position != position:
        return next_position, 0
    next_position = _html_tag_end(line, position, end)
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


def _label_bounds(
    line: str,
    position: int,
    end: int,
) -> tuple[int, int, bool] | None:
    """Return label bounds and image status for a bracketed construct."""
    if position >= end or _is_escaped(line, position):
        return None
    start_match = _LINK_LABEL_START.match(line, position, end)
    if start_match is None:
        return None
    start = start_match.end() - 1
    if _is_escaped(line, start):
        return None
    closing = _closing_label_position(line, start + 1, end)
    if closing == -1:
        return None
    is_image = start_match.group().startswith("!")
    return start + 1, closing, is_image


def _link_label_bounds(
    line: str,
    position: int,
    end: int,
) -> tuple[int, int, bool] | None:
    """Return label bounds and image status for an inline link."""
    bounds = _label_bounds(line, position, end)
    if bounds is None:
        return None
    label_start, closing, is_image = bounds
    if not line.startswith("(", closing + 1):
        return None
    return label_start, closing, is_image


def _link_destination_at(
    line: str,
    position: int,
    end: int,
) -> tuple[str, int, int, int, int, bool] | None:
    """Return destination, end, offset, label range and image status."""
    bounds = _link_label_bounds(line, position, end)
    if bounds is None:
        return None
    label_start, closing, is_image = bounds
    parsed = parse_markdown_link(line, closing + 2)
    if parsed is None:
        return None
    destination, next_position, destination_offset = parsed
    return (
        destination,
        next_position,
        destination_offset,
        label_start,
        closing,
        is_image,
    )


def _reference_label_end(line: str, start: int, end: int) -> int:
    """Return the closing bracket position of a reference label, or -1."""
    position = start
    while position < end:
        _, next_position = _code_span_at(line, position, end)
        if next_position != position:
            position = next_position
            continue
        char = line[position]
        if char == "\\":
            position += 2
            continue
        if char == "[":
            return -1
        if char == "]":
            return position
        position += 1
    return -1


def _reference_link_at(
    line: str,
    position: int,
    end: int,
) -> tuple[int, int, int, int, bool] | None:
    """Return label bounds and image status when a reference link starts."""
    bounds = _label_bounds(line, position, end)
    if bounds is None:
        return None
    label_start, closing, is_image = bounds
    if not line.startswith("[", closing + 1):
        return None
    reference_end = _reference_label_end(line, closing + 2, end)
    if reference_end == -1:
        return None
    return label_start, closing, closing + 2, reference_end, is_image


def _shortcut_reference_at(
    line: str,
    position: int,
    end: int,
    definitions: frozenset[str],
) -> tuple[int, bool] | None:
    """Return next position and link state for a resolved shortcut reference."""
    bounds = _label_bounds(line, position, end)
    if bounds is None:
        return None
    label_start, closing, is_image = bounds
    if line[closing + 1 : closing + 2] == "[":
        return None
    if normalize_label(line[label_start:closing]) not in definitions:
        return None
    return closing + 1, not is_image


def _record_link(
    line: str,
    destinations: list[tuple[str, int]],
    parsed: tuple[str, int, int, int, int, bool],
    definitions: frozenset[str],
) -> tuple[int, bool]:
    """Record a link and any nested destinations, returning position and link state."""
    destination, next_position, offset, label_start, label_end, is_image = parsed
    nested, _, nested_has_link = _scan_inline(
        line,
        label_start,
        label_end,
        definitions,
    )
    destinations.extend(nested)
    if is_image:
        destinations.append((destination, offset))
        return next_position, nested_has_link
    if not nested_has_link:
        destinations.append((destination, offset))
    return next_position, True


def _reference_label_text(
    line: str,
    parsed: tuple[int, int, int, int, bool],
) -> str:
    """Return the source text of a reference link's label."""
    label_start, label_end, reference_start, reference_end, _ = parsed
    if reference_start >= reference_end:
        return line[label_start:label_end]
    return line[reference_start:reference_end]


def _record_reference_link(
    line: str,
    destinations: list[tuple[str, int]],
    parsed: tuple[int, int, int, int, bool],
    definitions: frozenset[str],
) -> tuple[int, bool]:
    """Record nested reference-link content and return position and link state."""
    label_start, label_end, reference_start, reference_end, is_image = parsed
    nested, _, nested_has_link = _scan_inline(
        line,
        label_start,
        label_end,
        definitions,
    )
    destinations.extend(nested)
    resolved = normalize_label(_reference_label_text(line, parsed)) in definitions
    if is_image:
        next_position = reference_end + 1 if resolved else reference_start - 1
        return next_position, nested_has_link
    if resolved and not nested_has_link:
        return reference_end + 1, True
    return reference_start - 1, nested_has_link


def _scan_construct_at(
    state: _InlineScan,
    position: int,
) -> tuple[int, bool] | None:
    """Record an inline link, reference link or shortcut at a position."""
    reference = _reference_link_at(state.line, position, state.end)
    if reference is not None:
        return _record_reference_link(
            state.line,
            state.destinations,
            reference,
            state.definitions,
        )
    parsed = _link_destination_at(state.line, position, state.end)
    if parsed is not None:
        return _record_link(
            state.line,
            state.destinations,
            parsed,
            state.definitions,
        )
    return _shortcut_reference_at(
        state.line,
        position,
        state.end,
        state.definitions,
    )


def _scan_inline(
    line: str,
    start: int,
    end: int,
    definitions: frozenset[str],
) -> tuple[list[tuple[str, int]], list[tuple[str, int]], bool]:
    """Return link destinations, inline tokens and nested-link state."""
    destinations: list[tuple[str, int]] = []
    inline: list[tuple[str, int]] = []
    has_link = False
    state = _InlineScan(line, end, definitions, destinations)
    position = start
    while position < end:
        token, next_position = _code_span_at(line, position, end)
        if next_position != position:
            if token is not None:
                inline.append((token, position))
            position = next_position
            continue
        html_end = _html_tag_end(line, position, end)
        if html_end != position:
            position = html_end
            continue
        consumed = _scan_construct_at(state, position)
        if consumed is not None:
            position, link_found = consumed
            has_link = has_link or link_found
            continue
        position += 1
    return destinations, inline, has_link


def references_in_block(
    text: str,
    *,
    definitions: frozenset[str] = frozenset(),
) -> list[MarkdownReference]:
    """Return link and inline-code references found in one prose block.

    Parameters
    ----------
    text : str
        One joined prose paragraph block.
    definitions : frozenset[str], default frozenset()
        Normalized reference-definition labels available in the file.

    Returns
    -------
    list[MarkdownReference]
        Candidates in source order. Link paths are percent-decoded after the
        fragment is split; inline code paths stay literal.
    """
    definition = _DEFINITION_HEAD.match(text)
    if definition is not None and is_complete_definition(text):
        destination = normalize_destination(definition.group("destination"))
        return [
            MarkdownReference(
                reference=destination,
                path=_link_path(destination),
                offset=0,
                is_link=True,
            )
        ]
    destinations, inline, _ = _scan_inline(
        text,
        0,
        len(text),
        definitions,
    )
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
