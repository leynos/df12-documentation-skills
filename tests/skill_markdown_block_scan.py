"""Scan Markdown prose blocks for bundled-reference candidates.

The scan groups consecutive prose lines into paragraphs so that wrapped links
and code spans are parsed as one unit. Fenced examples, indented code blocks,
and container boundaries such as lists and block quotes are excluded.
"""

from __future__ import annotations

import re
import string
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Sequence

_TAB_WIDTH = 4
_CODE_INDENT = 4
_BACKTICK = "`"
_FENCE = re.compile(r"^\s*(?P<fence>`{3,}|~{3,})(?P<rest>.*)$")
_BLOCKQUOTE_MARKER = re.compile(r" {0,3}> ?")
_LIST_ITEM = re.compile(
    r"^(?P<prefix>(?P<indent>[ \t]*)(?P<marker>[-+*]|\d{1,9}[.)])"
    r"(?P<gap>[ \t]+))(?P<rest>.*)$"
)
_HEADING = re.compile(r"^ {0,3}#{1,6}(?:[ \t]|$)")
_REFERENCE_DEFINITION = re.compile(
    r"^\s{0,3}\[(?!\^)(?:[^\\\]\n]|\\.)+\]:\s*(?P<destination><[^>\n]+>|\S+)"
    r"""(?:\s+(?:"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|\((?:[^()\\\n]|\\.)*\)))?\s*$"""
)


def scan_prose_blocks(
    lines: Sequence[str],
) -> list[tuple[str, list[tuple[int, int]]]]:
    """Return prose paragraph blocks and each block's offset-to-line map.

    Parameters
    ----------
    lines : Sequence[str]
        Physical lines of one Markdown file, without line endings.

    Returns
    -------
    list[tuple[str, list[tuple[int, int]]]]
        Paragraph text and ``(offset, physical_line)`` pairs for each block.
    """
    blocks: list[tuple[str, list[tuple[int, int]]]] = []
    block_lines: list[tuple[int, str]] = []
    quote_depth: int | None = None
    for item in _unfenced_lines(lines):
        if item is None or not item.text.strip():
            _flush_block(blocks, block_lines)
            quote_depth = None
            continue
        quote_depth = _append_prose_line(blocks, block_lines, item, quote_depth)
    _flush_block(blocks, block_lines)
    return blocks


class _Container(NamedTuple):
    """An open block container and its content column."""

    kind: str
    column: int


class _ProseLine(NamedTuple):
    """A prose line with its physical line and block boundaries."""

    number: int
    text: str
    quote_depth: int
    starts_list_item: bool


class _BlockState(NamedTuple):
    """Block-scan state carried between Markdown lines."""

    containers: tuple[_Container, ...]
    fence: tuple[str, int, tuple[_Container, ...]] | None
    indented_code: bool
    paragraph_active: bool


class _LineMatch(NamedTuple):
    """Result of matching a line against existing containers."""

    containers: tuple[_Container, ...]
    remaining: str
    allow_any_marker: bool


class _OpenedLine(NamedTuple):
    """Result of opening new containers on a line."""

    text: str
    containers: tuple[_Container, ...]
    starts_list_item: bool
    opened_container: bool


def _append_prose_line(
    blocks: list[tuple[str, list[tuple[int, int]]]],
    block_lines: list[tuple[int, str]],
    item: _ProseLine,
    quote_depth: int | None,
) -> int:
    """Append one prose line and return the active blockquote depth."""
    if quote_depth is not None and item.quote_depth != quote_depth:
        _flush_block(blocks, block_lines)
    if block_lines and item.starts_list_item:
        _flush_block(blocks, block_lines)
    definition = None if block_lines else _reference_definition_text(item.text)
    if _HEADING.match(item.text) or definition is not None:
        _flush_block(blocks, block_lines)
        text = definition if definition is not None else item.text
        blocks.append((text, [(0, item.number)]))
        return item.quote_depth
    block_lines.append((item.number, item.text))
    return item.quote_depth


def _reference_definition_text(text: str) -> str | None:
    """Return a standalone reference definition, allowing a list marker."""
    if _REFERENCE_DEFINITION.match(text):
        return text
    item = _LIST_ITEM.match(text)
    if item is None:
        return None
    rest = item.group("rest")
    if _REFERENCE_DEFINITION.match(rest):
        return rest
    return None


def _gap_width(item: re.Match[str]) -> int:
    """Return the display width of whitespace after a list marker."""
    marker_end = _column_width(item.group("indent") + item.group("marker"))
    return _column_width(item.group("prefix")) - marker_end


def _list_content_indent(item: re.Match[str]) -> int:
    """Return the content column of a list item marker."""
    marker_end = _column_width(item.group("indent") + item.group("marker"))
    padding = _gap_width(item)
    if padding > _CODE_INDENT:
        padding = 1
    return marker_end + padding


def _list_item_content(item: re.Match[str]) -> str:
    """Return the content after a list marker and its effective padding."""
    padding = _gap_width(item)
    if padding > _CODE_INDENT:
        return " " * (padding - 1) + item.group("rest")
    return item.group("rest")


def _marker_number(marker: str) -> int | None:
    """Return the numeric start of an ordered list marker."""
    if marker[0] not in string.digits:
        return None
    return int(marker[:-1])


def _marker_can_interrupt_paragraph(marker: str) -> bool:
    """Return whether a list marker can interrupt an open paragraph."""
    number = _marker_number(marker)
    return number is None or number == 1


def _is_lazy_paragraph_line(text: str) -> bool:
    """Return whether text can lazily continue a list-item paragraph."""
    if not text.strip() or _HEADING.match(text):
        return False
    return _BLOCKQUOTE_MARKER.match(text) is None and _fence_match(text) is None


def _mismatched_list(
    matched: list[_Container],
    container: _Container,
    remaining: str,
    *,
    paragraph_active: bool,
) -> _LineMatch:
    """Return state after a list container does not match a line."""
    if _leading_width(remaining) < _CODE_INDENT and _LIST_ITEM.match(remaining):
        return _LineMatch(tuple(matched), remaining, allow_any_marker=True)
    if paragraph_active and _is_lazy_paragraph_line(remaining):
        matched.append(container)
    return _LineMatch(
        tuple(matched),
        remaining,
        allow_any_marker=False,
    )


def _match_containers(
    text: str,
    containers: tuple[_Container, ...],
    *,
    paragraph_active: bool,
) -> _LineMatch:
    """Return matching containers, remaining text and sibling allowance."""
    matched: list[_Container] = []
    remaining = text
    for container in containers:
        if container.kind == "quote":
            match = _BLOCKQUOTE_MARKER.match(remaining)
            if match is None:
                return _LineMatch(
                    tuple(matched),
                    remaining,
                    allow_any_marker=False,
                )
            remaining = remaining[match.end() :]
            matched.append(container)
            continue
        if not remaining.strip():
            matched.append(container)
            continue
        if _leading_width(remaining) >= container.column:
            remaining = _strip_columns(remaining, container.column)
            matched.append(container)
            continue
        return _mismatched_list(
            matched,
            container,
            remaining,
            paragraph_active=paragraph_active,
        )
    return _LineMatch(
        tuple(matched),
        remaining,
        allow_any_marker=False,
    )


def _marker_is_blocked(
    marker: str,
    *,
    paragraph_active: bool,
    allow_any_marker: bool,
) -> bool:
    """Return whether a list marker cannot open a new list item here."""
    if not paragraph_active or allow_any_marker:
        return False
    return not _marker_can_interrupt_paragraph(marker)


def _open_list_item(
    text: str,
    *,
    paragraph_active: bool,
    allow_any_marker: bool,
) -> tuple[int, str] | None:
    """Return content column and text when a new list item opens."""
    if _leading_width(text) >= _CODE_INDENT:
        return None
    item = _LIST_ITEM.match(text)
    if item is None:
        return None
    marker = item.group("marker")
    if _marker_is_blocked(
        marker,
        paragraph_active=paragraph_active,
        allow_any_marker=allow_any_marker,
    ):
        return None
    return _list_content_indent(item), _list_item_content(item)


def _open_containers(
    text: str,
    containers: tuple[_Container, ...],
    *,
    paragraph_active: bool,
    allow_any_marker: bool,
) -> _OpenedLine:
    """Open block quote and list containers at the start of a line."""
    opened = list(containers)
    remaining = text
    starts_list_item = False
    opened_any = False
    while True:
        quote = _BLOCKQUOTE_MARKER.match(remaining)
        if quote is not None:
            opened.append(_Container("quote", 0))
            remaining = remaining[quote.end() :]
            paragraph_active = False
            allow_any_marker = False
            opened_any = True
            continue
        item = _open_list_item(
            remaining,
            paragraph_active=paragraph_active,
            allow_any_marker=allow_any_marker,
        )
        if item is None:
            break
        column, remaining = item
        opened.append(_Container("list", column))
        starts_list_item = True
        opened_any = True
        paragraph_active = False
        allow_any_marker = False
    return _OpenedLine(
        remaining,
        tuple(opened),
        starts_list_item,
        opened_any,
    )


def _quote_depth(containers: tuple[_Container, ...]) -> int:
    """Return the number of block quote containers in a stack."""
    return sum(1 for container in containers if container.kind == "quote")


def _fence_step(
    line: str,
    state: _BlockState,
    fence: tuple[str, int, tuple[_Container, ...]],
) -> tuple[_BlockState, bool]:
    """Return updated state and whether the line was consumed by a fence."""
    char, length, fence_containers = fence
    match = _match_containers(
        line,
        fence_containers,
        paragraph_active=False,
    )
    if len(match.containers) != len(fence_containers):
        return state._replace(
            containers=match.containers,
            fence=None,
            indented_code=False,
            paragraph_active=False,
        ), False
    if _fence_closes(match.remaining, char, length):
        return state._replace(containers=match.containers, fence=None), True
    return state._replace(containers=match.containers), True


def _process_line(
    number: int,
    line: str,
    state: _BlockState,
) -> tuple[_BlockState, _ProseLine | None]:
    """Return updated block state and an optional prose line."""
    if state.fence is not None:
        state, consumed = _fence_step(line, state, state.fence)
        if consumed:
            return state, None
    match = _match_containers(
        line,
        state.containers,
        paragraph_active=state.paragraph_active,
    )
    if state.indented_code and _continues_indented_code(match.remaining):
        return state._replace(containers=match.containers), None
    if state.indented_code:
        state = state._replace(indented_code=False)
    if not match.remaining.strip():
        return _BlockState(
            containers=match.containers,
            fence=None,
            indented_code=False,
            paragraph_active=False,
        ), _ProseLine(
            number,
            "",
            0,
            starts_list_item=False,
        )
    opened = _open_containers(
        match.remaining,
        match.containers,
        paragraph_active=state.paragraph_active,
        allow_any_marker=match.allow_any_marker,
    )
    paragraph_active = False if opened.opened_container else state.paragraph_active
    if _starts_indented_code(opened.text, paragraph_active=paragraph_active):
        return _BlockState(
            containers=opened.containers,
            fence=None,
            indented_code=True,
            paragraph_active=False,
        ), None
    fence = _fence_match(opened.text)
    if fence is not None:
        fence_text = fence.group("fence")
        return _BlockState(
            containers=opened.containers,
            fence=(fence_text[0], len(fence_text), opened.containers),
            indented_code=False,
            paragraph_active=False,
        ), None
    prose = _ProseLine(
        number,
        opened.text,
        _quote_depth(opened.containers),
        opened.starts_list_item,
    )
    return _BlockState(
        containers=opened.containers,
        fence=None,
        indented_code=False,
        paragraph_active=_opens_paragraph(opened.text),
    ), prose


def _unfenced_lines(
    lines: Sequence[str],
) -> list[_ProseLine | None]:
    """Return non-excluded prose lines and boundary markers."""
    result: list[_ProseLine | None] = []
    state = _BlockState(
        containers=(),
        fence=None,
        indented_code=False,
        paragraph_active=False,
    )
    for number, line in enumerate(lines, 1):
        state, prose = _process_line(number, line, state)
        if prose is not None:
            result.append(prose)
        elif state.indented_code or state.fence is not None:
            result.append(None)
    return result


def _continues_indented_code(text: str) -> bool:
    """Return whether a line continues an indented code block."""
    return not text.strip() or _is_indented_code(text)


def _starts_indented_code(text: str, *, paragraph_active: bool) -> bool:
    """Return whether a line starts an indented code block."""
    return _is_indented_code(text) and not paragraph_active


def _opens_paragraph(text: str) -> bool:
    """Return whether a nonblank line opens or continues a paragraph."""
    if not text.strip() or _HEADING.match(text):
        return False
    return _reference_definition_text(text) is None


def _is_indented_code(text: str) -> bool:
    """Return whether a nonblank line is indented as a code block."""
    if not text.strip():
        return False
    return _leading_width(text) >= _CODE_INDENT


def _flush_block(
    blocks: list[tuple[str, list[tuple[int, int]]]],
    block_lines: list[tuple[int, str]],
) -> None:
    """Append accumulated lines as one paragraph block and clear them."""
    if not block_lines:
        return
    parts: list[str] = []
    line_map: list[tuple[int, int]] = []
    offset = 0
    for number, text in block_lines:
        line_map.append((offset, number))
        parts.append(text)
        offset += len(text) + 1
    blocks.append(("\n".join(parts), line_map))
    block_lines.clear()


def _fence_match(text: str) -> re.Match[str] | None:
    """Return a fence match for a validly indented fence line."""
    if _leading_width(text) >= _CODE_INDENT:
        return None
    match = _FENCE.match(text)
    if match is None:
        return None
    fence = match.group("fence")
    if fence[0] == _BACKTICK and _BACKTICK in match.group("rest"):
        return None
    return match


def _fence_closes(candidate: str, fence_char: str, fence_length: int) -> bool:
    """Return whether a candidate line closes the active fence."""
    match = _fence_match(candidate)
    if match is None:
        return False
    fence = match.group("fence")
    rest = match.group("rest").strip()
    return fence[0] == fence_char and len(fence) >= fence_length and not rest


def _column_width(text: str) -> int:
    """Return the display width of text with four-column tab stops."""
    return len(text.expandtabs(_TAB_WIDTH))


def _leading_width(line: str) -> int:
    """Return the display width of leading whitespace."""
    prefix_length = len(line) - len(line.lstrip(" \t"))
    return _column_width(line[:prefix_length])


def _strip_columns(line: str, columns: int) -> str:
    """Return a line after removing up to its leading indentation columns."""
    consumed = 0
    position = 0
    while position < len(line) and consumed < columns:
        char = line[position]
        if char == " ":
            consumed += 1
            position += 1
            continue
        if char != "\t":
            break
        next_stop = consumed + (_TAB_WIDTH - consumed % _TAB_WIDTH)
        if next_stop > columns:
            return " " * (next_stop - columns) + line[position + 1 :]
        consumed = next_stop
        position += 1
    return line[position:]
