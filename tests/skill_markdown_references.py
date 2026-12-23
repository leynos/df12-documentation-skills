"""Extract bundled-reference candidates from skill Markdown prose.

The scan groups consecutive prose lines into paragraphs so that wrapped links
and code spans are parsed as one unit. Fenced examples, including fences in
block quotes or list items, are excluded. Markdown link destinations are
decoded and percent-decoded; inline code paths remain literal.
"""

from __future__ import annotations

import html
import html.entities
import re
import string
import urllib.parse
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from collections.abc import Sequence

_CONTROL_CHAR_LIMIT = 0x20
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
_LINK_LABEL_START = re.compile(r"!?\[")
_TITLE_CLOSERS = {'"': '"', "'": "'", "(": ")"}
_LABEL_DELTAS = {"[": 1, "]": -1}
_REFERENCE_DEFINITION = re.compile(
    r"^\s{0,3}\[(?!\^)(?:[^\\\]\n]|\\.)+\]:\s*(?P<destination><[^>\n]+>|\S+)"
    r"""(?:\s+(?:"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|\((?:[^()\\\n]|\\.)*\)))?\s*$"""
)
_MARKDOWN_ESCAPE_OR_ENTITY = re.compile(
    r"""\\(?P<escaped>[!"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~])"""
    r"|&(?P<entity>#x[0-9A-Fa-f]+|#[0-9]+|[A-Za-z][A-Za-z0-9]+);"
)


class MarkdownReference(NamedTuple):
    """One bundled-reference candidate extracted from Markdown text."""

    reference: str
    path: str
    offset: int
    is_link: bool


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
        if item is None or not item[1].strip():
            _flush_block(blocks, block_lines)
            quote_depth = None
            continue
        quote_depth = _append_prose_line(blocks, block_lines, item, quote_depth)
    _flush_block(blocks, block_lines)
    return blocks


def _append_prose_line(
    blocks: list[tuple[str, list[tuple[int, int]]]],
    block_lines: list[tuple[int, str]],
    item: tuple[int, str, int],
    quote_depth: int | None,
) -> int:
    """Append one prose line and return the active blockquote depth."""
    number, stripped, depth = item
    if quote_depth is not None and depth != quote_depth:
        _flush_block(blocks, block_lines)
    standalone_definition = not block_lines and _REFERENCE_DEFINITION.match(stripped)
    if _HEADING.match(stripped) or standalone_definition:
        _flush_block(blocks, block_lines)
        blocks.append((stripped, [(0, number)]))
        return depth
    if block_lines and _starts_new_list_item(stripped, block_lines[0][1]):
        _flush_block(blocks, block_lines)
    block_lines.append((number, stripped))
    return depth


def _starts_new_list_item(text: str, block_start: str) -> bool:
    """Return whether text starts a list item in the block's context."""
    item = _LIST_ITEM.match(text)
    if item is None:
        return False
    if _marker_can_interrupt_paragraph(item.group("marker")):
        return True
    return _LIST_ITEM.match(block_start) is not None


def _list_content_indent(item: re.Match[str]) -> int:
    """Return the content column of a list item marker."""
    return _column_width(item.group("prefix"))


def _marker_can_interrupt_paragraph(marker: str) -> bool:
    """Return whether a list marker can interrupt an open paragraph."""
    if marker[0] not in string.digits:
        return True
    return marker in {"1.", "1)"}


def _start_list_line(
    text: str,
    depth: int,
    *,
    paragraph_active: bool,
) -> tuple[tuple[int, int], str, int]:
    """Return list context, candidate text, and stripped columns for a line."""
    item = _LIST_ITEM.match(text)
    if item is None or _leading_width(text) >= _CODE_INDENT:
        return (0, 0), text, 0
    marker = item.group("marker")
    if paragraph_active and not _marker_can_interrupt_paragraph(marker):
        return (0, 0), text, 0
    return (_list_content_indent(item), depth), text, 0


def _active_list_line(
    text: str,
    depth: int,
    context: tuple[int, int],
    *,
    paragraph_active: bool,
) -> tuple[tuple[int, int], str, int]:
    """Return list context, candidate text, and stripped columns for a line."""
    if not context[0] or depth != context[1]:
        return _start_list_line(
            text,
            depth,
            paragraph_active=paragraph_active,
        )
    if not text.strip():
        return context, text, 0
    if _leading_width(text) >= context[0]:
        candidate = _strip_columns(text, context[0])
        nested = _LIST_ITEM.match(candidate)
        if nested is not None and _leading_width(candidate) < _CODE_INDENT:
            indent = context[0] + _list_content_indent(nested)
            return (indent, depth), candidate, context[0]
        return context, candidate, context[0]
    item = _LIST_ITEM.match(text)
    if item is not None:
        return (_list_content_indent(item), depth), text, 0
    return _start_list_line(text, depth, paragraph_active=paragraph_active)


class _ScanState(NamedTuple):
    """Block-scan state carried between Markdown lines."""

    fence: tuple[str, int, int, int] | None
    indented_code: bool
    paragraph_active: bool
    list_context: tuple[int, int]


def _process_line(
    number: int,
    line: str,
    state: _ScanState,
) -> tuple[_ScanState, tuple[int, str, int] | None]:
    """Return updated scan state and an optional prose line."""
    if state.fence is not None:
        fence, reprocess = _next_fence_state(line, state.fence)
        if not reprocess:
            return _ScanState(
                fence=fence,
                indented_code=state.indented_code,
                paragraph_active=state.paragraph_active,
                list_context=state.list_context,
            ), None
        state = state._replace(fence=None)
    stripped, depth = _strip_blockquotes(line)
    list_context, candidate, base_columns = _active_list_line(
        stripped,
        depth,
        state.list_context,
        paragraph_active=state.paragraph_active,
    )
    if state.indented_code and _continues_indented_code(candidate):
        return state._replace(list_context=list_context), None
    if _starts_indented_code(
        candidate,
        paragraph_active=state.paragraph_active,
    ):
        return _ScanState(
            fence=None,
            indented_code=True,
            paragraph_active=False,
            list_context=list_context,
        ), None
    opened = _opening_fence(candidate, depth)
    if opened is not None:
        fence = (opened[0], opened[1], opened[2], opened[3] + base_columns)
        return _ScanState(
            fence=fence,
            indented_code=False,
            paragraph_active=False,
            list_context=list_context,
        ), None
    next_state = _ScanState(
        fence=None,
        indented_code=False,
        paragraph_active=_opens_paragraph(candidate),
        list_context=list_context,
    )
    return next_state, (number, stripped, depth)


def _unfenced_lines(
    lines: Sequence[str],
) -> list[tuple[int, str, int] | None]:
    """Return non-fenced lines and fence-boundary markers."""
    result: list[tuple[int, str, int] | None] = []
    state = _ScanState(
        fence=None,
        indented_code=False,
        paragraph_active=False,
        list_context=(0, 0),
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
    return bool(text.strip()) and not _HEADING.match(text)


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


def _column_width(text: str) -> int:
    """Return the display width of text with four-column tab stops."""
    return len(text.expandtabs(_TAB_WIDTH))


def _leading_width(line: str) -> int:
    """Return the display width of leading whitespace."""
    prefix_length = len(line) - len(line.lstrip(" \t"))
    return _column_width(line[:prefix_length])


def _strip_columns(line: str, columns: int) -> str:
    """Return a line after removing up to its leading indentation."""
    return line[min(columns, len(line) - len(line.lstrip(" "))) :]


def _after_list_indent(candidate: str, list_col: int) -> tuple[str | None, bool]:
    """Return fence content after list indentation and an item-ended flag."""
    if not list_col or not candidate.strip():
        return candidate, False
    if _leading_width(candidate) < list_col:
        return None, True
    return _strip_columns(candidate, list_col), False


def _next_fence_state(
    line: str,
    fence: tuple[str, int, int, int],
) -> tuple[tuple[str, int, int, int] | None, bool]:
    """Return updated fence state and whether to reprocess the line."""
    candidate, depth = _strip_blockquotes(line, fence[2])
    if depth < fence[2]:
        return None, True
    candidate, ended = _after_list_indent(candidate, fence[3])
    if ended:
        return None, True
    if candidate is not None and _fence_closes(candidate, fence[0], fence[1]):
        return None, False
    return fence, False


def _opening_fence(text: str, quote_depth: int) -> tuple[str, int, int, int] | None:
    """Return a fence state when a line opens a fenced block."""
    match = _fence_match(text)
    if match is not None:
        fence = match.group("fence")
        return fence[0], len(fence), quote_depth, 0
    item = _LIST_ITEM.match(text)
    if item is None:
        return None
    rest = item.group("rest")
    match = _fence_match(rest)
    if match is None:
        return None
    fence = match.group("fence")
    prefix = item.group("prefix") + rest[: match.start()]
    return fence[0], len(fence), quote_depth, _column_width(prefix)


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


def _normalize_destination(destination: str) -> str:
    """Return a destination without angle brackets and with Markdown decoded."""
    if destination.startswith("<") and destination.endswith(">"):
        destination = destination[1:-1]
    return _decode_markdown_destination(destination)


def _link_path(destination: str) -> str:
    """Return the percent-decoded link path before any literal fragment."""
    path_part = destination.split("#", 1)[0]
    return urllib.parse.unquote(path_part)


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
    closer = _TITLE_CLOSERS.get(opener)
    if closer is None:
        return -1
    forbidden = "(" if opener == "(" else None
    position = start + 1
    while position < len(line):
        char = line[position]
        if char == "\\":
            position += 2
            continue
        if char == forbidden:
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


def _parse_link_destination(line: str, start: int) -> tuple[str, int, int] | None:
    """Return destination text, next position, and destination offset."""
    position = _skip_whitespace(line, start)
    if position >= len(line):
        return None
    if line[position] == "<":
        end = _find_angle_destination_end(line, position + 1)
        if end == -1:
            return None
        destination = _normalize_destination(line[position : end + 1])
        return destination, end + 1, position
    end = _find_bare_destination_end(line, position)
    if end <= position:
        return None
    return _normalize_destination(line[position:end]), end, position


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


def _parse_markdown_link(line: str, start: int) -> tuple[str, int, int] | None:
    """Return a link destination, next position, and destination offset."""
    parsed = _parse_link_destination(line, start)
    if parsed is None:
        return None
    destination, position, destination_offset = parsed
    end = _after_optional_title(line, position)
    if end is None:
        return None
    return destination, end, destination_offset


def _is_escaped(line: str, position: int) -> bool:
    """Return whether the character at a position is backslash-escaped."""
    backslashes = 0
    index = position - 1
    while index >= 0 and line[index] == "\\":
        backslashes += 1
        index -= 1
    return backslashes % 2 == 1


def _find_closing_backticks(line: str, start: int, length: int, end: int) -> int:
    """Return the next backtick run of exactly the opening run's length."""
    position = line.find(_BACKTICK, start, end)
    while position != -1:
        run_end = position
        while run_end < end and line[run_end] == _BACKTICK:
            run_end += 1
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
    run_end = position
    while run_end < end and line[run_end] == _BACKTICK:
        run_end += 1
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


def _link_destination_at(
    line: str,
    position: int,
    end: int,
) -> tuple[str, int, int, int, int] | None:
    """Return destination, end, offset, and label range when a link starts."""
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
    parsed = _parse_markdown_link(line, closing + 2)
    if parsed is None:
        return None
    destination, next_position, destination_offset = parsed
    return destination, next_position, destination_offset, start + 1, closing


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
        destination = _normalize_destination(definition.group("destination"))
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
            path=token.split("#", 1)[0],
            offset=offset,
            is_link=False,
        )
        for token, offset in inline
    )
    return references
