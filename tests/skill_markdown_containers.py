"""Match and open Markdown block containers for the prose-block scanner.

CommonMark block quotes and list items change the indentation and continuation
context of the prose inside them. This module matches a line against the open
containers and opens any new containers, so that
``tests/skill_markdown_block_scan.py`` can exclude indented code and fenced
examples while scanning prose blocks for bundled references. Container matching
keeps list indentation relative to its parent container and treats block quote
markers with CommonMark tab stops and one optional padding column.
"""

from __future__ import annotations

import re
from typing import NamedTuple

from skill_markdown_indentation import (
    _CODE_INDENT,
    _LIST_ITEM,
    _TAB_WIDTH,
    _fence_match,
    _leading_width,
    _list_content_indent,
    _list_item_blocked,
    _list_item_can_interrupt_paragraph,
    _list_item_content,
    _normalize_leading_tabs,
    _strip_columns,
)

_QUOTE_INDENT_LIMIT = 3
_HEADING = re.compile(r"^ {0,3}#{1,6}(?:[ \t]|$)")
_THEMATIC_BREAK = re.compile(r"^ {0,3}(?P<char>[-*_])(?:[ \t]*(?P=char)){2,}[ \t]*$")
_SETEXT_UNDERLINE = re.compile(r"^ {0,3}(?:=+|-+)[ \t]*$")


class _Container(NamedTuple):
    """An open block container and its indentation from its parent content."""

    kind: str
    column: int


class _LineMatch(NamedTuple):
    """Result of matching a line against existing containers."""

    containers: tuple[_Container, ...]
    remaining: str
    allow_any_marker: bool
    column: int
    lazy: bool = False
    paragraph_active: bool = False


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


def _is_lazy_paragraph_line(text: str) -> bool:
    """Return whether text can lazily continue a container paragraph.

    CommonMark lets an omitted container marker continue an open paragraph
    only when the line cannot start a new block.  Ordered list markers other
    than an empty marker at indent clearance can therefore continue the quote
    lazily; only paragraph-interrupting lists break the container.
    """
    if not text.strip(" \t") or _HEADING.match(text):
        return False
    if _THEMATIC_BREAK.match(text):
        return False
    if _starts_paragraph_interrupting_list(text):
        return False
    return _match_quote_marker(text, 0) is None and _fence_match(text) is None


def _starts_list_marker(text: str) -> bool:
    """Return whether text begins a list marker at list-opening indentation."""
    return _leading_width(text) < _CODE_INDENT and _LIST_ITEM.match(text) is not None


def _starts_paragraph_interrupting_list(text: str) -> bool:
    """Return whether text opens a list that can interrupt a paragraph."""
    item = _LIST_ITEM.match(text)
    if item is None or _leading_width(text) >= _CODE_INDENT:
        return False
    return _list_item_can_interrupt_paragraph(item)


def _starts_block_boundary(text: str, *, lazy: bool = False) -> bool:
    """Return whether text starts a block that ends a pending definition."""
    if _HEADING.match(text) or _THEMATIC_BREAK.match(text):
        return True
    if _fence_match(text) is not None:
        return True
    return not lazy and _SETEXT_UNDERLINE.match(text) is not None


def _match_containers(
    text: str,
    containers: tuple[_Container, ...],
    *,
    paragraph_active: bool,
) -> _LineMatch:
    """Return matching containers, remaining text and sibling allowance."""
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
        paragraph_active=paragraph_active,
    )


def _match_quote_marker(text: str, column: int) -> tuple[str, int] | None:
    """Match a block quote marker and return remaining text and next column."""
    position = 0
    indent = 0
    while position < len(text) and text[position] in " \t":
        char = text[position]
        width = 1 if char == " " else _TAB_WIDTH - (column + indent) % _TAB_WIDTH
        if indent + width > _QUOTE_INDENT_LIMIT:
            break
        indent += width
        position += 1
    if position >= len(text) or text[position] != ">":
        return None
    column += indent + 1
    position += 1
    return _consume_quote_padding(text, position, column)


def _consume_quote_padding(
    text: str,
    position: int,
    column: int,
) -> tuple[str, int]:
    """Consume one optional padding column after a block quote marker."""
    if position >= len(text):
        return "", column
    char = text[position]
    if char == " ":
        return text[position + 1 :], column + 1
    if char == "\t":
        width = _TAB_WIDTH - column % _TAB_WIDTH
        return " " * (width - 1) + text[position + 1 :], column + 1
    return text[position:], column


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
        return _match_quote_container(
            context,
            paragraph_active=paragraph_active,
        )
    if not remaining.strip(" \t"):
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
    lazy = paragraph_active and _is_lazy_paragraph_line(remaining)
    if lazy:
        context.matched.extend(context.remaining_containers)
    return _LineMatch(
        tuple(context.matched),
        remaining,
        allow_any_marker=False,
        column=base,
        lazy=lazy,
        paragraph_active=lazy,
    )


def _match_quote_container(
    context: _MatchContext,
    *,
    paragraph_active: bool,
) -> tuple[str, int] | _LineMatch:
    """Match a block quote container against the current line."""
    matched = _match_quote_marker(context.text, context.column)
    if matched is None:
        return _mismatched_quote(
            _QuoteMismatch(
                context.matched,
                context.remaining_containers,
                context.text,
                context.column,
            ),
            paragraph_active=paragraph_active,
        )
    remaining, base = matched
    context.matched.append(context.container)
    return _normalize_leading_tabs(remaining, base), base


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
            lazy=True,
            paragraph_active=True,
        )
    return _LineMatch(
        tuple(mismatch.matched),
        mismatch.text,
        allow_any_marker=False,
        column=mismatch.column,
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
    if _list_item_blocked(
        item,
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
        matched = _match_quote_marker(remaining, base)
        if matched is not None:
            remaining, base = matched
            remaining = _normalize_leading_tabs(remaining, base)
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
