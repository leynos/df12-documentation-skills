"""Properties for the Markdown parsers used by bundled-reference checks.

The contract tests in ``test_skill_bundled_references.py`` and
``test_skill_bundled_reference_blocks.py`` pin named regressions. These
property tests assert the broader invariants of the destination parser,
indentation arithmetic, and code-span extraction.
"""

from __future__ import annotations

import string
import tempfile
from pathlib import Path

from hypothesis import given, settings
from hypothesis import strategies as st
from skill_markdown_block_scan import scan_prose_blocks
from skill_markdown_destinations import normalize_destination, parse_markdown_link
from skill_markdown_indentation import (
    _column_width_at,
    _normalize_leading_tabs,
    _strip_columns,
)
from skill_markdown_references import references_in_block
from skill_reference_support import report_factory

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


_FENCE_BODY_ALPHABET = "abcXYZ0123 `./_-"
_SCANNER_LINES = [
    "Read `references/alpha.md`.",
    "Second line `references/beta.md`.",
    "[guide]: references/guide.md",
    '  "Title"',
    "",
    "# Heading `references/heading.md`.",
    "---",
    "===",
    "~~~",
    "```",
    "    indented `references/indented.md`.",
]


_FENCE_SPEC = st.tuples(
    st.sampled_from(["`", "~"]),
    st.integers(min_value=3, max_value=6),
    st.text(alphabet="abcXYZ0123 ", max_size=8),
    st.integers(min_value=0, max_value=3),
    st.integers(min_value=0, max_value=3),
    st.integers(min_value=0, max_value=2),
)


def _fenced_lines(
    fence_spec: tuple[str, int, str, int, int, int],
    body: list[str],
) -> list[str]:
    """Return Markdown lines around a generated fenced block."""
    fence_char, length, info, open_indent, close_indent, close_extra = fence_spec
    fence = fence_char * length
    opening = " " * open_indent + fence + info
    closing = " " * close_indent + fence_char * (length + close_extra)
    body_lines = [f"Read `references/fenced.md` {line}".strip() for line in body]
    return [
        "Before `references/before.md`.",
        opening,
        *body_lines,
        closing,
        "After `references/after.md`.",
    ]


@settings(max_examples=100, deadline=None)
@given(
    fence_spec=_FENCE_SPEC,
    body=st.lists(
        st.text(alphabet=_FENCE_BODY_ALPHABET, min_size=1, max_size=24),
        min_size=1,
        max_size=3,
    ),
)
def test_fenced_content_is_never_scanned_as_prose(
    fence_spec: tuple[str, int, str, int, int, int],
    body: list[str],
) -> None:
    """A fenced block excludes its body and scanning resumes after its close."""
    lines = _fenced_lines(fence_spec, body)
    blocks = scan_prose_blocks(lines)
    joined = "\n".join(text for text, _ in blocks)

    assert "references/fenced.md" not in joined, (
        "fenced block content was scanned as prose"
    )
    assert "references/before.md" in joined, "prose before the fence was lost"
    assert "references/after.md" in joined, "prose after the fence was lost"


@settings(max_examples=100, deadline=None)
@given(lines=st.lists(st.sampled_from(_SCANNER_LINES), max_size=8))
def test_prose_block_line_maps_match_sources(lines: list[str]) -> None:
    """Every offset maps to a unique physical line and its source text."""
    blocks = scan_prose_blocks(lines)
    seen: set[int] = set()
    for text, line_map in blocks:
        assert line_map, "prose block has no line map"
        assert line_map[0][0] == 0, "block line map did not start at offset zero"
        offsets = [offset for offset, _ in line_map]
        numbers = [number for _, number in line_map]
        assert offsets == sorted(offsets), "block line offsets were not ascending"
        assert numbers == sorted(numbers), "block line numbers were not ascending"
        for offset, number in line_map:
            assert 1 <= number <= len(lines), "line map named a missing line"
            assert number not in seen, "physical line appeared in multiple blocks"
            seen.add(number)
            source = lines[number - 1]
            end = offset + len(source)
            assert text[offset:end] == source, (
                "block offset did not map back to its source line"
            )


@settings(max_examples=100, deadline=None)
@given(
    tokens=st.lists(
        st.sampled_from([
            "`references/a.md`",
            "[a](references/b.md)",
            "plain words",
            "`references/c.md`",
        ]),
        min_size=1,
        max_size=8,
    ),
)
def test_references_are_ordered_by_source_offset(tokens: list[str]) -> None:
    """References in one prose block are returned in ascending offset order."""
    text = " ".join(tokens)
    references = references_in_block(text)

    offsets = [reference.offset for reference in references]
    assert offsets == sorted(offsets), "references were not ordered by source offset"
    assert all(0 <= offset < len(text) for offset in offsets), (
        "reference offset fell outside the block text"
    )


@settings(max_examples=100, deadline=None)
@given(numbers=st.lists(st.integers(min_value=0, max_value=5), min_size=1, max_size=6))
def test_diagnostics_are_ordered_by_physical_line(numbers: list[int]) -> None:
    """Missing-bundled diagnostics follow the order of physical lines."""
    markdown = "".join(
        f"Read `references/absent-{number}.md`.\n\n" for number in numbers
    )
    with tempfile.TemporaryDirectory() as directory:
        report = report_factory(Path(directory))(markdown=markdown)
    reported_lines = [int(entry.split(":")[1]) for entry in report]

    assert reported_lines == sorted(reported_lines), (
        "missing-reference diagnostics were not ordered by physical line"
    )


@settings(max_examples=100, deadline=None)
@given(
    opener=st.sampled_from(['"', "'", "("]),
    content=st.text(alphabet="abcXYZ0123 ._-", max_size=12),
    indent=st.integers(min_value=0, max_value=3),
)
def test_definition_title_line_is_not_scanned_as_prose(
    opener: str,
    content: str,
    indent: int,
) -> None:
    """A generated title on the following line stays in its definition."""
    closer = {'"': '"', "'": "'", "(": ")"}[opener]
    title_line = (
        " " * indent + opener + f"See `references/title-only.md` {content}" + closer
    )
    markdown = f"[guide]: references/guide.md\n{title_line}\n\nRead [guide].\n"
    with tempfile.TemporaryDirectory() as directory:
        report = report_factory(Path(directory))(markdown=markdown)

    assert report == [], "definition title line was scanned as prose"


@settings(max_examples=100, deadline=None)
@given(
    fence_char=st.sampled_from(["`", "~"]),
    length=st.integers(min_value=3, max_value=6),
    trailing=st.sampled_from(["", " ", "\t", "\u00a0"]),
)
def test_only_space_and_tab_trailing_close_a_fence(
    fence_char: str,
    length: int,
    trailing: str,
) -> None:
    """Closing fences accept only space and tab trailing whitespace."""
    fence = fence_char * length
    lines = [
        fence,
        "Read `references/inside.md`.",
        fence + trailing,
        "Read `references/after-candidate.md`.",
        fence,
        "Read `references/after.md`.",
    ]
    blocks = scan_prose_blocks(lines)
    joined = "\n".join(text for text, _ in blocks)
    closes_early = trailing in {"", " ", "\t"}

    assert "references/inside.md" not in joined, "fenced content was scanned as prose"
    assert ("references/after-candidate.md" in joined) == closes_early, (
        "closing fence trailing whitespace was classified incorrectly"
    )
    assert ("references/after.md" in joined) == (not closes_early), (
        "text after the real closing fence was classified incorrectly"
    )
