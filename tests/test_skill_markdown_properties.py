"""Properties for the Markdown parsers used by bundled-reference checks.

The contract tests in ``test_skill_bundled_references.py`` and
``test_skill_bundled_reference_blocks.py`` pin named regressions. These
property tests assert the broader invariants of the destination parser,
indentation arithmetic, and code-span extraction.
"""

from __future__ import annotations

import string

from hypothesis import given, settings
from hypothesis import strategies as st
from skill_markdown_destinations import normalize_destination, parse_markdown_link
from skill_markdown_indentation import (
    _column_width_at,
    _normalize_leading_tabs,
    _strip_columns,
)
from skill_markdown_references import references_in_block

_PLAIN_CHARS = "abcXYZ0123._-/~!$%'*+;=:@|^"
_PUNCTUATION = string.punctuation


def _balanced_destination(max_pairs: int) -> st.SearchStrategy[str]:
    """Return a strategy generating a balanced bare destination."""
    inner = st.text(alphabet=_PLAIN_CHARS, min_size=1, max_size=8)
    pairs = st.tuples(inner, st.integers(min_value=0, max_value=max_pairs))

    def render(pair: tuple[str, int]) -> str:
        """Return text nested in the requested number of parentheses."""
        text, depth = pair
        return "(" * depth + text + ")" * depth

    return st.builds(render, pairs)


@settings(max_examples=100, deadline=None)
@given(destination=_balanced_destination(3))
def test_parse_markdown_link_accepts_balanced_destinations(destination: str) -> None:
    """A balanced destination is parsed through its closing parenthesis."""
    line = f"({destination})"
    parsed = parse_markdown_link(line, 1)

    assert parsed == (destination, len(line), 1), (
        "balanced destination was not parsed through its closing parenthesis"
    )


@settings(max_examples=100, deadline=None)
@given(
    left=st.text(alphabet=_PLAIN_CHARS, min_size=0, max_size=6),
    right=st.text(alphabet=_PLAIN_CHARS, min_size=0, max_size=6),
)
def test_parse_markdown_link_rejects_unbalanced_destinations(
    left: str,
    right: str,
) -> None:
    """An unclosed parenthesis in a bare destination is rejected."""
    line = f"({left}({right})"

    assert parse_markdown_link(line, 1) is None, "unbalanced destination was accepted"


@settings(max_examples=100, deadline=None)
@given(
    text=st.text(
        alphabet=_PUNCTUATION.replace("<", "").replace(">", "").replace("&", ""),
        max_size=10,
    )
)
def test_normalize_destination_decodes_backslash_escapes(text: str) -> None:
    """Backslash-escaped punctuation decodes back to the original text."""
    escaped = "".join("\\" + char for char in text)

    assert normalize_destination(escaped) == text, (
        "backslash-escaped punctuation did not decode to the original text"
    )


@settings(max_examples=100, deadline=None)
@given(text=st.text(alphabet=_PLAIN_CHARS + " ", max_size=20))
def test_normalize_destination_preserves_plain_text(text: str) -> None:
    """Text without angle brackets, escapes, or entities is unchanged."""
    assert normalize_destination(text) == text, (
        "plain destination text was changed by normalization"
    )


@settings(max_examples=100, deadline=None)
@given(
    prefix=st.text(alphabet=" \t", max_size=12),
    start=st.integers(min_value=0, max_value=12),
)
def test_column_width_at_matches_expanded_columns(prefix: str, start: int) -> None:
    """Tab-stop width equals expansion from the starting physical column."""
    expected = len((" " * start + prefix).expandtabs(4)) - start

    assert _column_width_at(prefix, start) == expected, (
        "tab-stop width did not match expanded columns"
    )


@settings(max_examples=100, deadline=None)
@given(
    prefix=st.text(alphabet=" \t", max_size=12),
    start=st.integers(min_value=0, max_value=12),
)
def test_normalize_leading_tabs_preserves_width(prefix: str, start: int) -> None:
    """Leading tabs normalize to spaces with the same display width."""
    normalized = _normalize_leading_tabs(prefix + "x", start)
    leading = normalized[: len(normalized) - 1]

    assert "\t" not in leading, "leading tabs were not normalized to spaces"
    assert _column_width_at(leading, start) == _column_width_at(prefix, start), (
        "normalized indentation changed display width"
    )


@settings(max_examples=100, deadline=None)
@given(
    prefix=st.text(alphabet=" \t", max_size=12),
    columns=st.integers(min_value=0, max_value=12),
    base=st.integers(min_value=0, max_value=8),
)
def test_strip_columns_removes_at_most_requested_width(
    prefix: str,
    columns: int,
    base: int,
) -> None:
    """Stripping columns removes the smaller of the indent and the request."""
    stripped = _strip_columns(prefix + "x", columns, base)
    remaining = stripped[: len(stripped) - 1]
    width = _column_width_at(prefix, base)
    expected = max(0, width - columns)

    assert stripped.endswith("x"), "stripping removed the trailing content"
    assert _column_width_at(remaining, base + columns) == expected, (
        "stripped indentation width was not the smaller of indent and request"
    )


@settings(max_examples=100, deadline=None)
@given(
    path=st.text(
        alphabet="abcdefghijklmnopqrstuvwxyz0123456789._-/",
        min_size=1,
        max_size=12,
    ),
    opening=st.integers(min_value=1, max_value=4),
    closing=st.integers(min_value=1, max_value=4),
)
def test_code_span_requires_equal_backtick_runs(
    path: str,
    opening: int,
    closing: int,
) -> None:
    """A code span is recognized only when its backtick runs match."""
    text = "`" * opening + path + "`" * closing
    references = references_in_block(text)

    expected = [path] if opening == closing else []
    path_list = [reference.path for reference in references]
    assert path_list == expected, (
        "code span extraction did not require equal backtick runs"
    )
