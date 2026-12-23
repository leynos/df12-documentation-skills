"""Recognize Markdown reference definitions and their continuation lines."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from skill_markdown_indentation import _LIST_ITEM

if TYPE_CHECKING:
    from collections.abc import Sequence

    from skill_markdown_block_scan import _ProseLine

_WRAPPED_DEFINITION_LINES = 3
_REFERENCE_DEFINITION = re.compile(
    r"^\s{0,3}\[(?!\^)(?:[^\\\]\n]|\\.)+\]:\s*(?P<destination><[^>\n]+>|\S+)"
    r"""(?:\s+(?:"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|\((?:[^()\\\n]|\\.)*\)))?\s*$"""
)
_DEFINITION_OPENER = re.compile(r"^\s{0,3}\[(?!\^)(?:[^\\\]\n]|\\.)+\]:\s*$")


def reference_definition_text(text: str) -> str | None:
    """Return a standalone reference definition, allowing a list marker.

    Parameters
    ----------
    text : str
        One Markdown line without its line ending.

    Returns
    -------
    str | None
        The definition text, stripped of any leading list marker, or ``None``
        when the line is not a standalone reference definition.
    """
    if _REFERENCE_DEFINITION.match(text):
        return text
    item = _LIST_ITEM.match(text)
    if item is None:
        return None
    rest = item.group("rest")
    if _REFERENCE_DEFINITION.match(rest):
        return rest
    return None


def wrapped_definition(
    items: Sequence[_ProseLine | None],
    index: int,
) -> tuple[str, list[tuple[int, int]], int] | None:
    """Return a wrapped reference definition starting at an item index.

    Parameters
    ----------
    items : Sequence[_ProseLine | None]
        Scanned lines, where ``None`` marks excluded content. ``index`` must
        be a valid index into this sequence.
    index : int
        Index of the candidate definition opener.

    Returns
    -------
    tuple[str, list[tuple[int, int]], int] | None
        Joined definition text, offset-to-physical-line map, and the index of
        the first line after the definition and any title line, or ``None``
        when no wrapped definition starts at ``index``.
    """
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


def single_line_definition(
    items: Sequence[_ProseLine | None],
    index: int,
) -> tuple[str, list[tuple[int, int]], int] | None:
    """Return a reference definition whose destination is on its first line.

    Parameters
    ----------
    items : Sequence[_ProseLine | None]
        Scanned lines, where ``None`` marks excluded content. ``index`` must
        be a valid index into this sequence.
    index : int
        Index of the candidate definition line.

    Returns
    -------
    tuple[str, list[tuple[int, int]], int] | None
        Definition text, offset-to-physical-line map, and the index of the
        first line after the definition and any following title line, or
        ``None`` when the line is not a reference definition.
    """
    first = items[index]
    if first is None:
        return None
    text = reference_definition_text(first.text)
    if text is None:
        return None
    line_map = [(0, first.number)]
    title = _definition_title(items, index + 1, first, text)
    if title is None:
        return text, line_map, index + 1
    title_text, number = title
    line_map.append((len(text) + 1, number))
    return f"{text}\n{title_text}", line_map, index + 2


def _definition_title(
    items: Sequence[_ProseLine | None],
    position: int,
    first: _ProseLine,
    joined: str,
) -> tuple[str, int] | None:
    """Return a title line completing a reference definition."""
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
    """Return a line that can continue a reference definition."""
    if position >= len(items):
        return None
    following = items[position]
    if following is None or not following.text.strip():
        return None
    if following.starts_list_item or following.quote_depth != first.quote_depth:
        return None
    return following
