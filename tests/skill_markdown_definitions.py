"""Recognize Markdown reference definitions and their continuation lines.

Reference definitions are link-like destinations that bundled-reference scanning
must still check without scanning their optional titles as prose. This module
recognizes standalone and multiline definitions, including wrapped destinations
and same-line or following-line titles, and reports their physical source lines.
``tests/skill_markdown_block_scan.py`` uses it to keep definition lines and
title lines in the block state, and ``tests/skill_markdown_references.py`` uses
it to extract destinations from complete definitions.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from skill_markdown_containers import _starts_block_boundary
from skill_markdown_destinations import _ESCAPABLE_PUNCTUATION
from skill_markdown_indentation import _LIST_ITEM

if TYPE_CHECKING:
    from collections.abc import Sequence

    from skill_markdown_block_scan import _ProseLine

_DEFINITION_LABEL = r"(?:[^\\\[\]\n]|\\[^\n]|\n)+"
_DEFINITION_HEAD = re.compile(
    rf"^[ \t]{{0,3}}\[(?!\^)(?P<label>{_DEFINITION_LABEL})\]:[ \t]*(?:\n[ \t]*)?"
    r"(?P<destination><(?:\\[^\n\r]|[^<>\\\n\r])*>|[^ \t\n\r\f\v]+)"
    r"(?P<rest>.*)$",
    re.DOTALL,
)
_DEFINITION_OPENER = re.compile(
    rf"^[ \t]{{0,3}}\[(?!\^)(?P<label>{_DEFINITION_LABEL})\]:[ \t]*$"
)
_DEFINITION_LABEL_START = re.compile(r"^[ \t]{0,3}\[(?!\^)(?:[^\\\[\]\n]|\\[^\n]|\n)*$")
_ANGLE_DESTINATION = re.compile(r"^<(?:\\[^\n\r]|[^<>\\\n\r])*>$")
_TITLE_OPENERS = {'"': '"', "'": "'", "(": ")"}
_TITLE_CLOSERS = frozenset(_TITLE_OPENERS.values())
_COMPLETE = "complete"
_COMPLETE_NO_TITLE = "complete-no-title"
_PARTIAL = "partial"
_INVALID = "invalid"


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
    candidate = _strip_list_marker(text)
    state, _ = _definition_status(candidate)
    if state == _COMPLETE:
        return candidate
    return None


_LABEL_WHITESPACE = re.compile(r"[ \t\r\n]+")


def normalize_label(label: str) -> str:
    """Return a CommonMark-normalized link label for matching.

    Parameters
    ----------
    label : str
        Link label source text, including any escapes or character
        references it contains.

    Returns
    -------
    str
        The label with ASCII spaces, tabs, and line endings collapsed to one
        space and case-folded. Escapes and character references are preserved;
        other Unicode whitespace is also preserved as label content.
    """
    return _LABEL_WHITESPACE.sub(" ", label).strip(" ").casefold()


def definition_label(text: str) -> str | None:
    """Return the normalized label of a complete reference definition.

    Parameters
    ----------
    text : str
        Candidate definition text, possibly joined across lines.

    Returns
    -------
    str | None
        The CommonMark-normalized definition label, or ``None`` when ``text``
        is not a complete reference definition.
    """
    head = _DEFINITION_HEAD.match(text)
    if head is None or not is_complete_definition(text):
        return None
    return normalize_label(head.group("label"))


def is_complete_definition(text: str) -> bool:
    """Return whether text is a complete reference definition.

    Parameters
    ----------
    text : str
        Candidate definition text, possibly joined across lines.

    Returns
    -------
    bool
        ``True`` when the text is a complete definition with a destination
        and an optional title, and ``False`` otherwise.
    """
    state, _ = _definition_status(text)
    return state in {_COMPLETE, _COMPLETE_NO_TITLE}


def definition_at(
    items: Sequence[_ProseLine | None],
    index: int,
) -> tuple[str, list[tuple[int, int]], int] | None:
    """Return a reference definition starting at an item index.

    Parameters
    ----------
    items : Sequence[_ProseLine | None]
        Scanned lines, where ``None`` marks excluded content. ``index`` must
        be a valid index into this sequence.
    index : int
        Index of the candidate definition's first line.

    Returns
    -------
    tuple[str, list[tuple[int, int]], int] | None
        Joined definition text, offset-to-physical-line map, and the index of
        the first line after the definition, including any continuation or
        title lines, or ``None`` when no definition starts at ``index``.
    """
    first = items[index]
    if first is None:
        return None
    start = _strip_list_marker(first.text)
    state, _ = _definition_status(start)
    if state == _INVALID:
        return None
    return _collect_definition(items, index, first, start)


def _collect_definition(
    items: Sequence[_ProseLine | None],
    index: int,
    first: _ProseLine,
    start: str,
) -> tuple[str, list[tuple[int, int]], int] | None:
    """Collect continuation lines for a reference definition."""
    parts = [start]
    line_map = [(0, first.number)]
    offset = len(start) + 1
    position = index + 1
    completed: tuple[str, list[tuple[int, int]], int] | None = None
    while True:
        joined = "\n".join(parts)
        state, _ = _definition_status(joined)
        if state == _COMPLETE:
            return joined, line_map, position
        if state == _COMPLETE_NO_TITLE:
            completed = (joined, list(line_map), position)
        following = _definition_continuation(items, position, first)
        if following is None:
            break
        if state == _COMPLETE_NO_TITLE and not _starts_title(following.text):
            break
        if _definition_status(f"{joined}\n{following.text}")[0] == _INVALID:
            break
        parts.append(following.text)
        line_map.append((offset, following.number))
        offset += len(following.text) + 1
        position += 1
    return completed


def advance_definition(
    previous: str | None,
    text: str,
) -> tuple[str | None, bool, bool]:
    """Advance a reference definition across one physical line.

    Parameters
    ----------
    previous : str | None
        Accumulated definition text from earlier lines, or ``None`` when no
        definition is open.
    text : str
        Content of the current line after container markers are removed.

    Returns
    -------
    tuple[str | None, bool, bool]
        The accumulated definition text to carry forward, whether the line
        belongs to a reference definition, and whether an incomplete candidate
        became invalid and the line instead continues its prose paragraph. A
        completed definition with a title returns ``(None, True, False)`` so
        the next line starts a new block.
    """
    if not text.strip(" \t"):
        return None, False, False
    candidate = text if previous is None else f"{previous}\n{text}"
    state, _ = _definition_status(candidate)
    if state == _COMPLETE:
        return None, True, False
    if state in {_COMPLETE_NO_TITLE, _PARTIAL}:
        return candidate, True, False
    if previous is not None and _definition_status(previous)[0] == _PARTIAL:
        return None, False, True
    return None, False, False


def _valid_definition_destination(destination: str) -> bool:
    """Return whether a definition destination has valid form."""
    if destination.startswith("<"):
        return _ANGLE_DESTINATION.fullmatch(destination) is not None
    return _parentheses_balanced(destination)


def _parentheses_balanced(text: str) -> bool:
    """Return whether unescaped parentheses in text are balanced."""
    depth = 0
    position = 0
    while position < len(text):
        if _escaped_at(text, position):
            position += 2
            continue
        depth += {"(": 1, ")": -1}.get(text[position], 0)
        if depth < 0:
            return False
        position += 1
    return depth == 0


def _escaped_at(text: str, position: int) -> bool:
    """Return whether a Markdown punctuation character is escaped here."""
    return (
        text[position] == "\\"
        and text[position + 1 : position + 2] in _ESCAPABLE_PUNCTUATION
    )


def _starts_title(text: str) -> bool:
    """Return whether a line begins a reference-definition title."""
    return text.lstrip(" \t\n")[:1] in _TITLE_OPENERS


def _strip_list_marker(text: str) -> str:
    """Return text without a leading list marker when present."""
    item = _LIST_ITEM.match(text)
    if item is None:
        return text
    return item.group("rest") or ""


def _valid_definition_label(label: str) -> bool:
    """Return whether a definition label contains non-whitespace content."""
    return not _LABEL_WHITESPACE.fullmatch(label)


def _definition_status(text: str) -> tuple[str, int]:
    """Return the definition state and title offset for accumulated text."""
    opener = _DEFINITION_OPENER.fullmatch(text)
    if opener is not None and _valid_definition_label(opener.group("label")):
        return _PARTIAL, -1
    head = _DEFINITION_HEAD.match(text)
    if head is None or not _valid_definition_head(head):
        if _DEFINITION_LABEL_START.fullmatch(text):
            return _PARTIAL, -1
        return _INVALID, -1
    rest = head.group("rest")
    if not rest.strip(" \t\n"):
        return _COMPLETE_NO_TITLE, -1
    return _title_definition_status(
        rest,
        len(head.group("destination")),
    )


def _valid_definition_head(head: re.Match[str]) -> bool:
    """Return whether a matched definition head has label and destination."""
    return _valid_definition_label(head.group("label")) and (
        _valid_definition_destination(head.group("destination"))
    )


def _title_definition_status(rest: str, title_offset: int) -> tuple[str, int]:
    """Return the definition state for text with trailing title content."""
    if rest[:1] not in " \t\n" or not _starts_title(rest):
        return _INVALID, -1
    state = _title_status(rest.lstrip(" \t\n"))
    if state == _INVALID:
        return _INVALID, -1
    return state, title_offset


def _title_status(text: str) -> str:
    """Return the state of a title text that has lost its leading space."""
    opener = text[:1]
    closer = _TITLE_OPENERS.get(opener)
    if closer is None:
        return _INVALID
    return _scan_title(text, opener, closer)


def _scan_title(text: str, opener: str, closer: str) -> str:
    """Scan a title for escapes, nested parentheses and its closing mark."""
    position = 1
    while position < len(text):
        char = text[position]
        if char == "\\":
            position += 2
            continue
        if char == closer:
            tail = text[position + 1 :].strip(" \t\n")
            return _COMPLETE if not tail else _INVALID
        if opener == "(" and char == "(":
            return _INVALID
        position += 1
    return _PARTIAL


def _definition_continuation(
    items: Sequence[_ProseLine | None],
    position: int,
    first: _ProseLine,
) -> _ProseLine | None:
    """Return a line that can continue a reference definition."""
    if position >= len(items):
        return None
    following = items[position]
    if following is None or not following.text.strip(" \t"):
        return None
    if following.starts_list_item or following.quote_depth != first.quote_depth:
        return None
    if _starts_block_boundary(following.text, lazy=following.lazy):
        return None
    return following
