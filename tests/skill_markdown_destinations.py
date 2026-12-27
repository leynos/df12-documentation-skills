"""Parse Markdown link destinations and titles.

Destinations may be angle-bracketed or bare with balanced parentheses, and
Markdown escapes and character references are decoded.
"""

from __future__ import annotations

import html
import html.entities
import re
import string

_CONTROL_CHAR_LIMIT = 0x20
_ASCII_WHITESPACE = " \t\n\v\f\r"
_ESCAPABLE_PUNCTUATION = frozenset(string.punctuation)
_TITLE_PATTERNS = {
    '"': re.compile(r'\\.|["]'),
    "'": re.compile(r"\\.|[']"),
    "(": re.compile(r"\\.|[()]"),
}
_ANGLE_SCAN = re.compile(r"\\.|[<>\n\r]")
_PAREN_DELTAS = {"(": 1, ")": -1}
_MARKDOWN_ESCAPE_OR_ENTITY = re.compile(
    r"""\\(?P<escaped>[!"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~])"""
    r"|&(?P<entity>#[xX][0-9A-Fa-f]+|#[0-9]+|[A-Za-z][A-Za-z0-9]+);"
)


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


def normalize_destination(destination: str) -> str:
    """Return a destination without angle brackets and with Markdown decoded.

    Parameters
    ----------
    destination : str
        Raw Markdown link destination, optionally enclosed in angle brackets.

    Returns
    -------
    str
        Destination with angle brackets removed, Markdown escapes decoded, and
        character references decoded where recognised.
    """
    if destination.startswith("<") and destination.endswith(">"):
        destination = destination[1:-1]
    return _decode_markdown_destination(destination)


def _find_angle_destination_end(line: str, start: int) -> int:
    """Return the index of the closing > for an angle destination."""
    for match in _ANGLE_SCAN.finditer(line, start):
        delimiter = match.group()
        if delimiter == ">":
            return match.start()
        if delimiter in {"<", "\n", "\r"}:
            return -1
    return -1


def _bare_destination_step(line: str, position: int, depth: int) -> tuple[int, int]:
    """Return the next position and parenthesis depth within a destination."""
    char = line[position]
    if char == "\\":
        if line[position + 1 : position + 2] in _ESCAPABLE_PUNCTUATION:
            return position + 2, depth
        return position + 1, depth
    if char in _ASCII_WHITESPACE or ord(char) < _CONTROL_CHAR_LIMIT:
        return -1, depth
    delta = _PAREN_DELTAS.get(char, 0)
    if not delta:
        return position + 1, depth
    next_depth = depth + delta
    if next_depth < 0:
        return -1, depth
    return position + 1, next_depth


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
    pattern = _TITLE_PATTERNS.get(opener)
    if pattern is None:
        return -1
    for match in pattern.finditer(line, start + 1):
        delimiter = match.group()
        if delimiter.startswith("\\"):
            continue
        if delimiter == "(":
            return -1
        return match.end()
    return -1


def _skip_whitespace(line: str, position: int) -> int:
    """Return the next non-whitespace position in a line."""
    while position < len(line) and line[position] in _ASCII_WHITESPACE:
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
        destination = normalize_destination(line[position : end + 1])
        return destination, end + 1, position
    end = _find_bare_destination_end(line, position)
    if end <= position:
        return None
    return normalize_destination(line[position:end]), end, position


def _close_paren(line: str, position: int) -> int | None:
    """Return the position after a closing parenthesis, or None."""
    return position + 1 if line.startswith(")", position) else None


def _after_optional_title(line: str, start: int) -> int | None:
    """Return the position after a closing parenthesis following a title."""
    position = _skip_whitespace(line, start)
    closed = _close_paren(line, position)
    if closed is not None:
        return closed
    if position == start or position >= len(line):
        return None
    end = _find_title_end(line, position)
    if end == -1:
        return None
    return _close_paren(line, _skip_whitespace(line, end))


def parse_markdown_link(line: str, start: int) -> tuple[str, int, int] | None:
    """Return a link destination, next position, and destination offset.

    Parameters
    ----------
    line : str
        The Markdown text containing the link.
    start : int
        The position immediately after the opening parenthesis of the link.

    Returns
    -------
    tuple[str, int, int] | None
        A tuple of the normalized destination, the position after the closing
        parenthesis, and the offset where the destination starts, or ``None``
        when no valid destination and optional title are present.
    """
    parsed = _parse_link_destination(line, start)
    if parsed is None:
        return None
    destination, position, destination_offset = parsed
    end = _after_optional_title(line, position)
    if end is None:
        return None
    return destination, end, destination_offset
