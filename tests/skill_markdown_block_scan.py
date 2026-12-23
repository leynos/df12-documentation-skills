"""Scan Markdown prose blocks for bundled-reference candidates.

The scan groups consecutive prose lines into paragraphs so that wrapped links
and code spans are parsed as one unit. Fenced examples, indented code blocks,
and container boundaries such as lists and block quotes are excluded.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, NamedTuple

from skill_markdown_indentation import (
    _CODE_INDENT,
    _column_width_at,
    _fence_closes,
    _fence_match,
    _leading_width,
    _list_content_indent,
    _list_item_content,
    _marker_can_interrupt_paragraph,
    _marker_is_blocked,
    _normalize_leading_tabs,
    _strip_columns,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

_WRAPPED_DEFINITION_LINES = 3
_BLOCKQUOTE_MARKER = re.compile(r" {0,3}> ?")
_LIST_ITEM = re.compile(
    r"^(?P<prefix>(?P<indent>[ \t]*)(?P<marker>[-+*]|\d{1,9}[.)])"
    r"(?P<gap>[ \t]+))(?P<rest>.*)$"
)
_HEADING = re.compile(r"^ {0,3}#{1,6}(?:[ \t]|$)")
_THEMATIC_BREAK = re.compile(r"^ {0,3}(?P<char>[-*_])(?:[ \t]*(?P=char)){2,}[ \t]*$")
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
    items = _unfenced_lines(lines)
    index = 0
    while index < len(items):
        item = items[index]
        if item is None or not item.text.strip():
            _flush_block(blocks, block_lines)
            quote_depth = None
            index += 1
            continue
        if block_lines and item.starts_list_item:
            _flush_block(blocks, block_lines)
            quote_depth = None
        wrapped = None if block_lines else _wrapped_definition(items, index)
        if wrapped is not None:
            text, line_map, index = wrapped
            blocks.append((text, line_map))
            quote_depth = item.quote_depth
            continue
        quote_depth = _append_prose_line(blocks, block_lines, item, quote_depth)
        index += 1
    _flush_block(blocks, block_lines)
    return blocks


class _Container(NamedTuple):
    """An open block container and its indentation from its parent content."""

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
    column: int


class _OpenedLine(NamedTuple):
    """Result of opening new containers on a line."""

    text: str
    containers: tuple[_Container, ...]
    starts_list_item: bool
    opened_container: bool
    column: int


class _OpenContext(NamedTuple):
    """Container-opening context for one line."""

    containers: tuple[_Container, ...]
    paragraph_active: bool
    allow_any_marker: bool
    column: int


class _QuoteMismatch(NamedTuple):
    """Containers remaining when a quote marker does not match."""

    matched: list[_Container]
    remaining: tuple[_Container, ...]
    text: str
    column: int


class _MatchContext(NamedTuple):
    """State while matching one container against a line."""

    container: _Container
    matched: list[_Container]
    remaining_containers: tuple[_Container, ...]
    text: str
    column: int


_DEFINITION_OPENER = re.compile(r"^\s{0,3}\[(?!\^)(?:[^\\\]\n]|\\.)+\]:\s*$")


def _wrapped_definition(
    items: Sequence[_ProseLine | None],
    index: int,
) -> tuple[str, list[tuple[int, int]], int] | None:
    """Return a wrapped reference definition starting at an item index."""
    first = items[index]
    if first is None or not _DEFINITION_OPENER.match(first.text):
        return None
    parts = [first.text]
    line_map = [(0, first.number)]
    offset = len(first.text) + 1
    position = index + 1
    while position < len(items) and len(parts) < _WRAPPED_DEFINITION_LINES:
        following = _definition_continuation(items, position, first)
        if following is None:
            break
        parts.append(following.text)
        line_map.append((offset, following.number))
        offset += len(following.text) + 1
        joined = "\n".join(parts)
        if _REFERENCE_DEFINITION.match(joined):
            title = _definition_title(items, position + 1, first, joined)
            if title is not None:
                text, number = title
                return (
                    f"{joined}\n{text}",
                    [*line_map, (offset, number)],
                    position + 2,
                )
            return joined, line_map, position + 1
        position += 1
    return None


def _definition_title(
    items: Sequence[_ProseLine | None],
    position: int,
    first: _ProseLine,
    joined: str,
) -> tuple[str, int] | None:
    """Return a title line completing a wrapped reference definition."""
    title = _definition_continuation(items, position, first)
    if title is None:
        return None
    if _REFERENCE_DEFINITION.match(f"{joined}\n{title.text}") is None:
        return None
    return title.text, title.number


def _definition_continuation(
    items: Sequence[_ProseLine | None],
    position: int,
    first: _ProseLine,
) -> _ProseLine | None:
    """Return a line that can continue a wrapped reference definition."""
    if position >= len(items):
        return None
    following = items[position]
    if following is None or not following.text.strip():
        return None
    if following.starts_list_item or following.quote_depth != first.quote_depth:
        return None
    return following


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
    if _HEADING.match(item.text) or _THEMATIC_BREAK.match(item.text):
        _flush_block(blocks, block_lines)
        blocks.append((item.text, [(0, item.number)]))
        return item.quote_depth
    if definition is not None:
        _flush_block(blocks, block_lines)
        blocks.append((definition, [(0, item.number)]))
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


def _is_lazy_paragraph_line(text: str) -> bool:
    """Return whether text can lazily continue a container paragraph."""
    if not text.strip() or _HEADING.match(text):
        return False
    if _THEMATIC_BREAK.match(text):
        return False
    if _starts_paragraph_interrupting_list(text):
        return False
    return _BLOCKQUOTE_MARKER.match(text) is None and _fence_match(text) is None


def _starts_paragraph_interrupting_list(text: str) -> bool:
    """Return whether text opens a list that can interrupt a paragraph."""
    item = _LIST_ITEM.match(text)
    if item is None or _leading_width(text) >= _CODE_INDENT:
        return False
    return _marker_can_interrupt_paragraph(item.group("marker"))


def _matching_containers(
    text: str,
    containers: tuple[_Container, ...],
    *,
    paragraph_active: bool,
) -> _LineMatch:
    """Return containers matching at the start of a line."""
    matched: list[_Container] = []
    remaining = _normalize_leading_tabs(text, 0)
    base = 0
    for index, container in enumerate(containers):
        result = _match_container(
            _MatchContext(
                container,
                matched,
                containers[index:],
                remaining,
                base,
            ),
            paragraph_active=paragraph_active,
        )
        if isinstance(result, _LineMatch):
            return result
        remaining, base = result
    return _LineMatch(
        tuple(matched),
        remaining,
        allow_any_marker=False,
        column=base,
    )


def _match_container(
    context: _MatchContext,
    *,
    paragraph_active: bool,
) -> tuple[str, int] | _LineMatch:
    """Match one container and return new text and column or a result."""
    container = context.container
    remaining = context.text
    base = context.column
    if container.kind == "quote":
        match = _BLOCKQUOTE_MARKER.match(remaining)
        if match is None:
            return _mismatched_quote(
                _QuoteMismatch(
                    context.matched,
                    context.remaining_containers,
                    remaining,
                    base,
                ),
                paragraph_active=paragraph_active,
            )
        base += _column_width_at(match.group(), base)
        context.matched.append(container)
        return _normalize_leading_tabs(remaining[match.end() :], base), base
    if not remaining.strip():
        context.matched.append(container)
        return remaining, base
    if _leading_width(remaining) >= container.column:
        remaining = _strip_columns(remaining, container.column, base)
        base += container.column
        context.matched.append(container)
        return _normalize_leading_tabs(remaining, base), base
    if _leading_width(remaining) < _CODE_INDENT and _LIST_ITEM.match(remaining):
        return _LineMatch(
            tuple(context.matched),
            remaining,
            allow_any_marker=True,
            column=base,
        )
    if paragraph_active and _is_lazy_paragraph_line(remaining):
        context.matched.extend(context.remaining_containers)
    return _LineMatch(
        tuple(context.matched),
        remaining,
        allow_any_marker=False,
        column=base,
    )


def _mismatched_quote(
    mismatch: _QuoteMismatch,
    *,
    paragraph_active: bool,
) -> _LineMatch:
    """Return state when a block quote marker is absent from a line."""
    if paragraph_active and _is_lazy_paragraph_line(mismatch.text):
        mismatch.matched.extend(mismatch.remaining)
    return _LineMatch(
        tuple(mismatch.matched),
        mismatch.text,
        allow_any_marker=False,
        column=mismatch.column,
    )


def _match_containers(
    text: str,
    containers: tuple[_Container, ...],
    *,
    paragraph_active: bool,
) -> _LineMatch:
    """Return matching containers, remaining text and sibling allowance."""
    return _matching_containers(
        text,
        containers,
        paragraph_active=paragraph_active,
    )


def _open_list_item(
    text: str,
    *,
    paragraph_active: bool,
    allow_any_marker: bool,
    base: int,
) -> tuple[int, str] | None:
    """Return content column and text when a new list item opens."""
    if _leading_width(text) >= _CODE_INDENT or _THEMATIC_BREAK.match(text):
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
    return _list_content_indent(item, base), _list_item_content(item, base)


def _open_containers(
    text: str,
    context: _OpenContext,
) -> _OpenedLine:
    """Open block quote and list containers at the start of a line."""
    opened = list(context.containers)
    remaining = _normalize_leading_tabs(text, context.column)
    base = context.column
    starts_list_item = False
    opened_any = False
    while True:
        quote = _BLOCKQUOTE_MARKER.match(remaining)
        if quote is not None:
            base += _column_width_at(quote.group(), base)
            remaining = _normalize_leading_tabs(remaining[quote.end() :], base)
            opened.append(_Container("quote", 0))
            opened_any = True
            context = context._replace(
                paragraph_active=False,
                allow_any_marker=False,
                column=base,
            )
            continue
        item = _open_list_item(
            remaining,
            paragraph_active=context.paragraph_active,
            allow_any_marker=context.allow_any_marker,
            base=base,
        )
        if item is None:
            break
        next_column, remaining = item
        opened.append(_Container("list", next_column - base))
        base = next_column
        starts_list_item = True
        opened_any = True
        context = context._replace(
            paragraph_active=False,
            allow_any_marker=False,
            column=base,
        )
    return _OpenedLine(
        remaining,
        tuple(opened),
        starts_list_item,
        opened_any,
        base,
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
    if not match.remaining.strip():
        return _block_state(match.containers), _ProseLine(
            number,
            "",
            0,
            starts_list_item=False,
        )
    opened = _open_containers(
        match.remaining,
        _OpenContext(
            match.containers,
            state.paragraph_active,
            match.allow_any_marker,
            match.column,
        ),
    )
    if _starts_indented_code(
        opened.text,
        paragraph_active=opened.opened_container or state.paragraph_active,
    ):
        return _block_state(opened.containers, indented_code=True), None
    fence = _fence_match(opened.text)
    if fence is not None:
        return _fence_state(opened.containers, fence), None
    prose = _ProseLine(
        number,
        opened.text,
        _quote_depth(opened.containers),
        opened.starts_list_item,
    )
    return _block_state(
        opened.containers,
        paragraph_active=_opens_paragraph(opened.text),
    ), prose


def _block_state(
    containers: tuple[_Container, ...],
    *,
    fence: tuple[str, int, tuple[_Container, ...]] | None = None,
    indented_code: bool = False,
    paragraph_active: bool = False,
) -> _BlockState:
    """Return a block state for a line."""
    return _BlockState(
        containers=containers,
        fence=fence,
        indented_code=indented_code,
        paragraph_active=paragraph_active,
    )


def _fence_state(
    containers: tuple[_Container, ...],
    fence: re.Match[str],
) -> _BlockState:
    """Return state for a line opening a fenced block."""
    fence_text = fence.group("fence")
    return _block_state(
        containers,
        fence=(fence_text[0], len(fence_text), containers),
    )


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
    if _THEMATIC_BREAK.match(text):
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
