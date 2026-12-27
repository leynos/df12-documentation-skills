"""Measure Markdown indentation columns and list markers.

Indentation uses four-column tab stops. List marker padding follows CommonMark's
one-to-four-space rule, and fence matching respects indentation limits.
"""

from __future__ import annotations

import re
import string

_TAB_WIDTH = 4
_CODE_INDENT = 4
_BACKTICK = "`"
_FENCE = re.compile(r"^[ \t]*(?P<fence>`{3,}|~{3,})(?P<rest>.*)$")
_LIST_ITEM = re.compile(
    r"^(?P<prefix>(?P<indent>[ \t]*)(?P<marker>[-+*]|\d{1,9}[.)]))"
    r"(?:(?P<gap>[ \t]+)(?P<rest>.*))?$"
)


def _column_width(text: str) -> int:
    """Return the display width of text with four-column tab stops."""
    return len(text.expandtabs(_TAB_WIDTH))


def _column_width_at(text: str, start: int) -> int:
    """Return the display width of text starting at a column."""
    column = start
    for char in text:
        if char == "\t":
            column += _TAB_WIDTH - column % _TAB_WIDTH
        else:
            column += 1
    return column - start


def _normalize_leading_tabs(text: str, column: int) -> str:
    """Replace leading tabs with spaces using physical column stops."""
    prefix_length = len(text) - len(text.lstrip(" \t"))
    prefix = text[:prefix_length]
    if "\t" not in prefix:
        return text
    width = _column_width_at(prefix, column)
    return " " * width + text[prefix_length:]


def _leading_width(line: str) -> int:
    """Return the display width of leading whitespace."""
    prefix_length = len(line) - len(line.lstrip(" \t"))
    return _column_width(line[:prefix_length])


def _strip_columns(line: str, columns: int, base: int = 0) -> str:
    """Return a line after removing up to its leading indentation columns."""
    target = base + columns
    column = base
    position = 0
    while position < len(line) and column < target:
        char = line[position]
        if char == " ":
            column += 1
            position += 1
            continue
        if char != "\t":
            break
        next_stop = column + (_TAB_WIDTH - column % _TAB_WIDTH)
        if next_stop > target:
            return " " * (next_stop - target) + line[position + 1 :]
        column = next_stop
        position += 1
    return line[position:]


def _gap_width(item: re.Match[str], base: int) -> int:
    """Return the display width of whitespace after a list marker."""
    gap = item.group("gap")
    if gap is None:
        return 0
    prefix = item.group("indent") + item.group("marker")
    marker_end = base + _column_width_at(prefix, base)
    return _column_width_at(gap, marker_end)


def _list_item_rest(item: re.Match[str]) -> str:
    """Return the item text after a list marker and its gap."""
    return item.group("rest") or ""


def _list_content_indent(item: re.Match[str], base: int) -> int:
    """Return the content column of a list item marker."""
    prefix = item.group("indent") + item.group("marker")
    marker_end = base + _column_width_at(prefix, base)
    padding = _gap_width(item, base)
    if not _list_item_rest(item) or padding > _CODE_INDENT:
        padding = 1
    return marker_end + padding


def _list_item_content(item: re.Match[str], base: int) -> str:
    """Return the content after a list marker and its effective padding."""
    padding = _gap_width(item, base)
    rest = _list_item_rest(item)
    if not rest:
        return ""
    if padding > _CODE_INDENT:
        return " " * (padding - 1) + rest
    return rest


def _marker_number(marker: str) -> int | None:
    """Return the numeric start of an ordered list marker."""
    if marker[0] not in string.digits:
        return None
    return int(marker[:-1])


def _marker_can_interrupt_paragraph(marker: str) -> bool:
    """Return whether a list marker can interrupt an open paragraph."""
    number = _marker_number(marker)
    return number is None or number == 1


def _list_item_is_empty(item: re.Match[str]) -> bool:
    """Return whether a list item has no content after its marker."""
    return not _list_item_rest(item)


def _list_item_can_interrupt_paragraph(item: re.Match[str]) -> bool:
    """Return whether a list item can interrupt an open paragraph."""
    if _list_item_is_empty(item):
        return False
    return _marker_can_interrupt_paragraph(item.group("marker"))


def _list_item_blocked(
    item: re.Match[str],
    *,
    paragraph_active: bool,
    allow_any_marker: bool,
) -> bool:
    """Return whether a paragraph blocks a new list item here."""
    if not paragraph_active or allow_any_marker:
        return False
    return not _list_item_can_interrupt_paragraph(item)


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
    rest = match.group("rest").strip(" \t")
    return fence[0] == fence_char and len(fence) >= fence_length and not rest
