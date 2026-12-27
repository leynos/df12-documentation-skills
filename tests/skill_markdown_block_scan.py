"""Scan Markdown prose blocks for bundled-reference candidates.

The scan groups consecutive prose lines into paragraphs so that wrapped links
and code spans are parsed as one unit. Fenced examples, indented code blocks,
and container boundaries such as lists and block quotes are excluded.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, NamedTuple

from skill_markdown_containers import (
    _HEADING,
    _SETEXT_UNDERLINE,
    _THEMATIC_BREAK,
    _Container,
    _LineMatch,
    _match_containers,
    _open_containers,
    _OpenContext,
    _OpenedLine,
    _quote_depth,
    _starts_block_boundary,
)
from skill_markdown_definitions import (
    advance_definition,
    definition_at,
    reference_definition_text,
)
from skill_markdown_indentation import (
    _CODE_INDENT,
    _fence_closes,
    _fence_match,
    _leading_width,
)

if TYPE_CHECKING:
    import re
    from collections.abc import Sequence


class _ProseLine(NamedTuple):
    """A prose line with its physical line and block boundaries."""

    number: int
    text: str
    quote_depth: int
    starts_list_item: bool
    lazy: bool = False
    definition: bool = False


class _BlockState(NamedTuple):
    """Block-scan state carried between Markdown lines."""

    containers: tuple[_Container, ...]
    fence: tuple[str, int, tuple[_Container, ...]] | None
    indented_code: bool
    paragraph_active: bool
    definition: str | None = None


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
        if item is None or not item.text.strip(" \t"):
            _flush_block(blocks, block_lines)
            quote_depth = None
            index += 1
            continue
        quote_depth = _flush_at_boundary(
            blocks,
            block_lines,
            item,
            quote_depth,
        )
        definition = _definition_block(items, index) if item.definition else None
        if definition is not None:
            text, line_map, index = definition
            blocks.append((text, line_map))
            quote_depth = item.quote_depth
            continue
        quote_depth = _append_prose_line(blocks, block_lines, item, quote_depth)
        index += 1
    _flush_block(blocks, block_lines)
    return blocks


def _flush_at_boundary(
    blocks: list[tuple[str, list[tuple[int, int]]]],
    block_lines: list[tuple[int, str]],
    item: _ProseLine,
    quote_depth: int | None,
) -> int | None:
    """Flush prose when a list item or quote depth changes block."""
    if block_lines and item.starts_list_item:
        _flush_block(blocks, block_lines)
        quote_depth = None
    if quote_depth is not None and item.quote_depth != quote_depth:
        _flush_block(blocks, block_lines)
    return quote_depth


def _definition_block(
    items: Sequence[_ProseLine | None],
    index: int,
) -> tuple[str, list[tuple[int, int]], int] | None:
    """Return a standalone reference definition at an item index."""
    return definition_at(items, index)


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
    if _starts_standalone_block(
        item.text,
        block_lines=block_lines,
        lazy=item.lazy,
    ):
        _flush_block(blocks, block_lines)
        blocks.append((item.text, [(0, item.number)]))
        return item.quote_depth
    block_lines.append((item.number, item.text))
    return item.quote_depth


def _starts_standalone_block(
    text: str,
    *,
    block_lines: list[tuple[int, str]],
    lazy: bool = False,
) -> bool:
    """Return whether a line forms its own block instead of prose."""
    if _HEADING.match(text) or _THEMATIC_BREAK.match(text):
        return True
    if lazy:
        return False
    return bool(block_lines) and _SETEXT_UNDERLINE.match(text) is not None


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
    paragraph_active = state.paragraph_active or state.definition is not None
    match = _match_containers(
        line,
        state.containers,
        paragraph_active=paragraph_active,
    )
    if state.indented_code and _continues_indented_code(match.remaining):
        return state._replace(containers=match.containers), None
    if not match.remaining.strip(" \t"):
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
            match.paragraph_active,
            match.allow_any_marker,
            match.column,
        ),
    )
    return _opened_state(number, opened, match, state)


def _opened_state(
    number: int,
    opened: _OpenedLine,
    match: _LineMatch,
    state: _BlockState,
) -> tuple[_BlockState, _ProseLine | None]:
    """Return block state and prose line for an opened line."""
    carried, paragraph_continues, is_definition = _carry_definition(
        state,
        opened,
        lazy=match.lazy,
    )
    if is_definition:
        return _definition_state(opened.containers, carried), _prose_line(
            number,
            opened,
            match,
            definition=True,
        )
    if _starts_indented_code(opened.text, paragraph_active=paragraph_continues):
        return _block_state(opened.containers, indented_code=True), None
    fence = _fence_match(opened.text)
    if fence is not None:
        return _fence_state(opened.containers, fence), None
    if not paragraph_continues:
        carried, consumed, _ = advance_definition(None, opened.text)
        if consumed:
            return _definition_state(opened.containers, carried), _prose_line(
                number,
                opened,
                match,
                definition=True,
            )
    prose = _prose_line(number, opened, match)
    return _block_state(
        opened.containers,
        paragraph_active=_opens_paragraph(
            opened.text,
            paragraph_active=paragraph_continues,
            lazy=match.lazy,
        ),
    ), prose


def _carry_definition(
    state: _BlockState,
    opened: _OpenedLine,
    *,
    lazy: bool = False,
) -> tuple[str | None, bool, bool]:
    """Return carried definition text, paragraph continuation and line role."""
    paragraph_continues = (
        state.paragraph_active
        and not opened.opened_container
        and not opened.starts_list_item
    )
    if state.definition is None or opened.opened_container:
        return None, paragraph_continues, False
    if _starts_block_boundary(opened.text, lazy=lazy):
        return None, paragraph_continues, False
    carried, consumed, paragraph_continues = advance_definition(
        state.definition,
        opened.text,
    )
    if consumed:
        return carried, False, True
    if paragraph_continues:
        return None, True, False
    return None, False, False


def _definition_state(
    containers: tuple[_Container, ...],
    definition: str | None,
) -> _BlockState:
    """Return block state for a reference-definition line."""
    return _BlockState(
        containers=containers,
        fence=None,
        indented_code=False,
        paragraph_active=False,
        definition=definition,
    )


def _prose_line(
    number: int,
    opened: _OpenedLine,
    match: _LineMatch,
    *,
    definition: bool = False,
) -> _ProseLine:
    """Return a prose line for an opened line."""
    return _ProseLine(
        number,
        opened.text,
        _quote_depth(opened.containers),
        opened.starts_list_item,
        match.lazy,
        definition,
    )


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
    return not text.strip(" \t") or _is_indented_code(text)


def _starts_indented_code(text: str, *, paragraph_active: bool) -> bool:
    """Return whether a line starts an indented code block."""
    return _is_indented_code(text) and not paragraph_active


def _opens_paragraph(
    text: str,
    *,
    paragraph_active: bool,
    lazy: bool = False,
) -> bool:
    """Return whether a nonblank line opens or continues a paragraph."""
    if not text.strip(" \t") or _HEADING.match(text):
        return False
    if _THEMATIC_BREAK.match(text):
        return False
    if paragraph_active:
        return lazy or not _SETEXT_UNDERLINE.match(text)
    return reference_definition_text(text) is None


def _is_indented_code(text: str) -> bool:
    """Return whether a nonblank line is indented as a code block."""
    if not text.strip(" \t"):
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
