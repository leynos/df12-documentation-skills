"""Contract: block boundaries for pending definitions and empty list items.

Pending reference definitions end at CommonMark block starts, bare list markers
are valid empty items, and empty items cannot interrupt active paragraphs.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from skill_reference_support import (
    assert_missing as _assert_missing,
)
from skill_reference_support import (
    report_expected as _report_expected,
)
from skill_reference_support import (
    report_factory,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


@pytest.fixture
def missing_report(tmp_path: Path) -> Callable[..., list[str]]:
    """Return a factory that reports problems for a fixture skill tree."""
    return report_factory(tmp_path)


@pytest.mark.parametrize(
    "boundary",
    ["# Heading", "***", "---", "===", "- "],
    ids=["heading", "asterisk-break", "dash-break", "equals-setext", "dash-item"],
)
def test_pending_definition_ends_at_block_boundary(
    missing_report: Callable[..., list[str]],
    boundary: str,
) -> None:
    """A block start ends a pending title and scans the following line."""
    _assert_missing(
        missing_report,
        (
            '[guide]: references/guide.md "Unclosed\n'
            f"{boundary}\n"
            "Read `references/absent.md`.\n"
            '"\n'
        ),
        _report_expected("references/absent.md", line=3),
        "pending definition absorbed a block boundary",
    )


@pytest.mark.parametrize(
    "boundary",
    ["# Heading", "***", "---", "===", "- "],
    ids=["heading", "asterisk-break", "dash-break", "equals-setext", "dash-item"],
)
def test_definition_opener_ends_at_block_boundary(
    missing_report: Callable[..., list[str]],
    boundary: str,
) -> None:
    """A block start ends a pending opener and scans the following line."""
    _assert_missing(
        missing_report,
        f"[guide]:\n{boundary}\nRead `references/absent.md`.\n",
        _report_expected("references/absent.md", line=3),
        "definition opener absorbed a block boundary",
    )


@pytest.mark.parametrize(
    ("prefix", "boundary"),
    [
        ("> ", "> # Heading"),
        ("> ", "> ***"),
        ("> ", "> ---"),
        ("> ", "> ==="),
        ("> ", "> - "),
        ("> ", "# Heading"),
        ("> ", "***"),
        ("> ", "---"),
    ],
    ids=[
        "quoted-heading",
        "quoted-asterisk-break",
        "quoted-dash-break",
        "quoted-equals-setext",
        "quoted-dash-item",
        "lazy-heading",
        "lazy-asterisk-break",
        "lazy-dash-break",
    ],
)
def test_pending_quoted_definition_ends_at_explicit_or_lazy_boundary(
    missing_report: Callable[..., list[str]],
    prefix: str,
    boundary: str,
) -> None:
    """A quoted or lazy block start ends a quoted pending definition."""
    follow = f"{prefix}Read `references/absent.md`.\n"
    _assert_missing(
        missing_report,
        (f'{prefix}[guide]: references/guide.md "Unclosed\n{boundary}\n{follow}'),
        _report_expected("references/absent.md", line=3),
        "quoted pending definition absorbed a block boundary",
    )


def test_quoted_continuation_and_lazy_setext_preserve_title(
    missing_report: Callable[..., list[str]],
) -> None:
    """Ordinary quoted continuation and lazy underline keep a valid title."""
    _assert_missing(
        missing_report,
        ('> [guide]: references/absent.md "Unclosed\n> continued\n> "\n\n[guide]\n'),
        _report_expected("references/absent.md", line=1),
        "quoted continuation was mistaken for a block boundary",
    )
    _assert_missing(
        missing_report,
        ('> [guide]: references/absent.md "Unclosed\n===\n> "\n\n[guide]\n'),
        _report_expected("references/absent.md", line=1),
        "lazy setext underline ended a quoted definition title",
    )


def test_multiline_title_without_boundary_stays_definition(
    missing_report: Callable[..., list[str]],
) -> None:
    """Indented underline and continuation lines remain title text."""
    _assert_missing(
        missing_report,
        ('[guide]: references/absent.md "Unclosed\n    ===\ncontinued\n"\n\n[guide]\n'),
        _report_expected("references/absent.md", line=1),
        "multiline definition title crossed a non-boundary line",
    )


@pytest.mark.parametrize(
    ("marker", "indent"),
    [("-", "      "), ("1.", "       ")],
    ids=["bullet", "ordered"],
)
def test_bare_marker_opens_empty_item_before_indented_code(
    missing_report: Callable[..., list[str]],
    marker: str,
    indent: str,
) -> None:
    """A bare list marker makes a six-space continuation indented code."""
    assert (
        missing_report(
            markdown=f"{marker}\n{indent}Read `references/example.md`.\n",
        )
        == []
    ), "bare marker did not open a list item before indented code"


def test_bare_marker_keeps_item_prose_visible(
    missing_report: Callable[..., list[str]],
) -> None:
    """A five-space continuation after a bare marker is item prose."""
    _assert_missing(
        missing_report,
        "-\n     Read `references/absent.md`.\n",
        _report_expected("references/absent.md", line=2),
        "bare marker hid item prose",
    )


def test_non_marker_with_hyphen_prefix_is_prose(
    missing_report: Callable[..., list[str]],
) -> None:
    """A hyphenated word is not a list marker, so its continuation is prose."""
    _assert_missing(
        missing_report,
        "-word\n      Read `references/absent.md`.\n",
        _report_expected("references/absent.md", line=2),
        "hyphenated word was mistaken for a list marker",
    )


def test_empty_sibling_item_keeps_indented_code_excluded(
    missing_report: Callable[..., list[str]],
) -> None:
    """An empty sibling marker opens an item whose continuation is code."""
    assert (
        missing_report(
            markdown="* item\n* \n      Read `references/example.md`.\n",
        )
        == []
    ), "empty sibling marker did not keep indented code excluded"


@pytest.mark.parametrize(
    "marker",
    ["* ", "+ ", "1. ", "2. ", "*", "1."],
)
def test_empty_marker_cannot_interrupt_active_paragraph(
    missing_report: Callable[..., list[str]],
    marker: str,
) -> None:
    """An empty marker splits no paragraph, so the reference stays visible."""
    _assert_missing(
        missing_report,
        f"Example: `text\n{marker}\n` and `references/absent.md`.\n",
        _report_expected("references/absent.md", line=3),
        "empty marker interrupted an active paragraph",
    )


def test_empty_marker_at_block_start_still_opens_list(
    missing_report: Callable[..., list[str]],
) -> None:
    """An empty marker at a block start opens a list before following prose."""
    _assert_missing(
        missing_report,
        "-\nRead `references/absent.md`.\n",
        _report_expected("references/absent.md", line=2),
        "empty marker at block start did not leave following prose visible",
    )


@pytest.mark.parametrize(
    "markdown",
    [
        "[guide\nlabel]: references/absent-wrapped-label.md\n",
        "[guide\nlabel]:\n  references/absent-wrapped-label.md\n",
        "- [guide\n  label]: references/absent-wrapped-label.md\n",
        "> [guide\n> label]: references/absent-wrapped-label.md\n",
    ],
    ids=["same-line", "next-line", "list-item", "block-quote"],
)
def test_wrapped_reference_label_definition_is_checked(
    missing_report: Callable[..., list[str]],
    markdown: str,
) -> None:
    """A reference label that wraps across lines still defines its target."""
    _assert_missing(
        missing_report,
        markdown,
        _report_expected("references/absent-wrapped-label.md"),
        "wrapped reference label definition was not reported",
    )


def test_wrapped_reference_label_definition_hides_title_prose(
    missing_report: Callable[..., list[str]],
) -> None:
    """A wrapped definition title stays in the definition, not prose."""
    assert (
        missing_report(
            markdown=(
                "[guide\nlabel]: references/guide.md "
                '"See `references/title-only.md`"\n\n'
                "[guide\nlabel]\n"
            ),
        )
        == []
    ), "wrapped definition title leaked into prose"


def test_wrapped_reference_label_cannot_interrupt_a_paragraph(
    missing_report: Callable[..., list[str]],
) -> None:
    """A wrapped definition-like line cannot interrupt an open paragraph."""
    _assert_missing(
        missing_report,
        (
            "Intro\n[guide\nlabel]: references/guide.md\n"
            "    Read `references/absent.md`.\n"
        ),
        _report_expected("references/absent.md", line=4),
        "wrapped label definition interrupted an open paragraph",
    )


@pytest.mark.parametrize(
    "label",
    ["[bad]]", "label]bad]"],
    ids=["nested-opening", "trailing-closing"],
)
def test_invalid_wrapped_label_definition_leaves_prose_scanned(
    missing_report: Callable[..., list[str]],
    label: str,
) -> None:
    """An invalid wrapped label stays prose so following links are checked."""
    _assert_missing(
        missing_report,
        f"[guide\n{label}: [guide](references/absent-invalid.md)\n",
        _report_expected("references/absent-invalid.md", line=2),
        "invalid wrapped definition hid its prose link",
    )


def test_unresolved_reference_label_leaves_following_inline_link(
    missing_report: Callable[..., list[str]],
) -> None:
    """An unresolved full reference leaves its second bracket to start a link."""
    _assert_missing(
        missing_report,
        "[unused][real](references/absent.md)\n",
        _report_expected("references/absent.md"),
        "unresolved reference label consumed a following inline link",
    )


def test_escaped_html_like_text_does_not_hide_links(
    missing_report: Callable[..., list[str]],
) -> None:
    """An escaped angle bracket is text, so a link inside it is still checked."""
    _assert_missing(
        missing_report,
        'See \\<span title="[real](references/absent.md)">.\n',
        _report_expected("references/absent.md"),
        "escaped HTML-like text hid a missing link",
    )


def test_nested_link_after_html_attribute_is_still_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """A real nested link after an HTML tag is still checked."""
    _assert_missing(
        missing_report,
        (
            '[<span title="[x]">[inner](references/absent-inner.md)</span>]'
            "(references/guide.md)\n\n[x]: references/guide.md\n"
        ),
        _report_expected("references/absent-inner.md"),
        "nested link after an HTML attribute was not reported",
    )


def test_html_comment_with_hyphens_does_not_hide_outer_destination(
    missing_report: Callable[..., list[str]],
) -> None:
    """A CommonMark HTML comment with internal hyphens is skipped whole."""
    _assert_missing(
        missing_report,
        (
            "[before <!-- a -- [x](references/guide.md) --> after]"
            "(references/absent-outer.md)\n"
        ),
        _report_expected("references/absent-outer.md"),
        "double-hyphen HTML comment hid or changed a link destination",
    )


@pytest.mark.parametrize(
    "markdown",
    [
        (
            "[before <!--> [inner](references/absent-inner.md) after]"
            "(references/guide.md)\n"
        ),
        (
            "[before <!---> [inner](references/absent-inner.md) after]"
            "(references/guide.md)\n"
        ),
    ],
    ids=["empty-short-comment", "arrow-short-comment"],
)
def test_short_html_comment_does_not_hide_nested_link(
    missing_report: Callable[..., list[str]],
    markdown: str,
) -> None:
    """Short HTML comment forms do not swallow a following nested link."""
    _assert_missing(
        missing_report,
        markdown,
        _report_expected("references/absent-inner.md"),
        "short HTML comment hid a nested link destination",
    )


def test_nbsp_only_definition_reports_missing_destination(
    missing_report: Callable[..., list[str]],
) -> None:
    """A non-breaking space satisfies CommonMark label-content requirements."""
    _assert_missing(
        missing_report,
        "[\u00a0]: references/absent.md\n",
        _report_expected("references/absent.md"),
        "non-breaking-space-only definition was not treated as a definition",
    )


@pytest.mark.parametrize(
    "markdown",
    [
        (
            "[before [x] after](references/absent-outer.md)\n\n"
            "[x\u00a0y]: references/guide.md\n"
        ),
        (
            "[before [x\u00a0y] after](references/absent-outer.md)\n\n"
            "[x y]: references/guide.md\n"
        ),
    ],
    ids=["definition-label-nbsp", "shortcut-label-nbsp"],
)
def test_non_breaking_space_kept_in_reference_labels(
    missing_report: Callable[..., list[str]],
    markdown: str,
) -> None:
    """Non-breaking spaces remain label content for matching and validity."""
    _assert_missing(
        missing_report,
        markdown,
        _report_expected("references/absent-outer.md"),
        "non-breaking space label was normalized or rejected incorrectly",
    )


def test_unresolved_reference_label_code_span_is_prose(
    missing_report: Callable[..., list[str]],
) -> None:
    """An unresolved reference-shaped label keeps its inline code as prose."""
    _assert_missing(
        missing_report,
        "[Read `references/absent.md`][unknown]\n",
        _report_expected("references/absent.md"),
        "unresolved reference-link label code span was hidden as a label",
    )


def test_resolved_reference_label_code_span_is_excluded(
    missing_report: Callable[..., list[str]],
) -> None:
    """A resolved reference link still hides inline code inside its label."""
    assert (
        missing_report(
            markdown=(
                "[Read `references/absent.md`][guide]\n\n[guide]: references/guide.md\n"
            ),
        )
        == []
    ), "resolved reference-link label code span was reported as prose"


def test_non_interrupting_ordered_marker_preserves_lazy_quote(
    missing_report: Callable[..., list[str]],
) -> None:
    """An ordered marker other than 1 cannot interrupt a quoted paragraph."""
    _assert_missing(
        missing_report,
        "> Example: `text\n2. item\n` and `references/absent.md`.\n",
        _report_expected("references/absent.md", line=3),
        "non-interrupting ordered marker split a lazy quote continuation",
    )


def test_paragraph_interrupting_ordered_marker_keeps_code_split(
    missing_report: Callable[..., list[str]],
) -> None:
    """A marker that starts at 1 splits a paragraph as CommonMark requires."""
    assert (
        missing_report(
            markdown="> Example: `text\n1. item\n` and `references/absent.md`.\n",
        )
        == []
    ), "paragraph-interrupting ordered marker did not split the quote"
