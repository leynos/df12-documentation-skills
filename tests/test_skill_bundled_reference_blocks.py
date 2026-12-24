"""Contract: bundled-reference scanning across block boundaries.

Fenced examples, indented code, list and block-quote containers, and reference
definitions must not hide or invent bundled references in shipped skills.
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
from skill_reference_support import (
    write_text as _write_text,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path


@pytest.fixture
def missing_report(tmp_path: Path) -> Callable[..., list[str]]:
    """Return a factory that reports problems for a fixture skill tree."""
    return report_factory(tmp_path)


@pytest.mark.parametrize(
    ("marker", "indent"),
    [("-", "  "), ("1.", "   ")],
    ids=["bullet-list", "ordered-list"],
)
def test_list_item_fences_are_excluded(
    missing_report: Callable[..., list[str]],
    marker: str,
    indent: str,
) -> None:
    """Fences opened in list items are excluded and scanning resumes."""
    _assert_missing(
        missing_report,
        (
            f"{marker} ```markdown\n"
            f"{indent}Read `references/inside-list-example.md`.\n"
            f"{indent}```\n\n"
            "Read `references/absent-after-list.md`.\n"
        ),
        _report_expected("references/absent-after-list.md", line=5),
        "list-item fence did not hide its example or resume scanning",
    )


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(
            (
                (
                    "- ```markdown\n"
                    "  Read `references/inside-unclosed-list.md`.\n"
                    "Read `references/absent-after-list-exit.md`.\n"
                ),
                "references/absent-after-list-exit.md",
                3,
                "line after a list-item exit was not scanned",
            ),
            id="list-fence-exit",
        ),
        pytest.param(
            (
                (
                    "Example:\n\n"
                    "    Read `references/indented-example.md`.\n\n"
                    "Read `references/absent-after-indented-code.md`.\n"
                ),
                "references/absent-after-indented-code.md",
                5,
                "indented code block was not excluded or scanning did not resume",
            ),
            id="indented-code",
        ),
        pytest.param(
            (
                "- Example:\n\n    Read `references/absent-list-continuation.md`.\n",
                "references/absent-list-continuation.md",
                3,
                "list continuation paragraph was mistaken for indented code",
            ),
            id="list-continuation",
        ),
        pytest.param(
            (
                (
                    "- Example:\n\n"
                    "      Read `references/inside-list-code.md`.\n\n"
                    "Read `references/absent-after-list-code.md`.\n"
                ),
                "references/absent-after-list-code.md",
                5,
                "indented code inside a list was scanned",
            ),
            id="list-indented-code",
        ),
        pytest.param(
            (
                (
                    "Example:\n\n"
                    "    ```text\n"
                    "    Read `references/hidden-indented.md`.\n"
                    "Read `references/absent-after-indented-fence.md`.\n"
                ),
                "references/absent-after-indented-fence.md",
                5,
                "indented fence-like code hid a later reference",
            ),
            id="indented-fence-like",
        ),
        pytest.param(
            (
                "- Example:\n\n\tRead `references/absent-list-tab.md`.\n",
                "references/absent-list-tab.md",
                3,
                "tab-indented list continuation was mistaken for indented code",
            ),
            id="list-tab-continuation",
        ),
        pytest.param(
            (
                "-     Example\n\n    Read `references/absent-padding.md`.\n",
                "references/absent-padding.md",
                3,
                "list marker padding was counted as content indentation",
            ),
            id="list-marker-padding",
        ),
        pytest.param(
            (
                (
                    "- Outer\n"
                    "  - Inner\n\n"
                    "  Outer again\n\n"
                    "    Read `references/absent-nested.md`.\n"
                ),
                "references/absent-nested.md",
                6,
                "nested list ancestors were lost after dedenting",
            ),
            id="nested-list-context",
        ),
        pytest.param(
            (
                "- Item\ncontinued text\n\n    Read `references/absent-lazy.md`.\n",
                "references/absent-lazy.md",
                4,
                "lazy continuation closed the list context",
            ),
            id="lazy-list-continuation",
        ),
        pytest.param(
            (
                "- Item\n\n  > quoted\n\n    Read `references/absent-quote.md`.\n",
                "references/absent-quote.md",
                5,
                "block quote inside a list reset the list context",
            ),
            id="list-blockquote",
        ),
        pytest.param(
            (
                (
                    "- Intro\n"
                    "  2. continuation\n\n"
                    "    Read `references/absent-nested-marker.md`.\n"
                ),
                "references/absent-nested-marker.md",
                4,
                "non-one nested ordered marker changed list indentation",
            ),
            id="nested-non-one-marker",
        ),
        pytest.param(
            (
                (
                    "1. Intro\n\n"
                    "   Example: `unfinished\n"
                    "2. Read `references/absent-sibling.md`.\n"
                ),
                "references/absent-sibling.md",
                4,
                "list membership was lost across a paragraph boundary",
            ),
            id="list-membership-across-paragraph",
        ),
        pytest.param(
            (
                "Intro `unfinished\n01. Read `references/absent-zero.md`.\n",
                "references/absent-zero.md",
                2,
                "leading-zero ordered marker did not interrupt a paragraph",
            ),
            id="leading-zero-ordered-marker",
        ),
        pytest.param(
            (
                (
                    "- ```markdown\n"
                    "\tRead `references/inside-tab-fence.md`.\n"
                    "\t```\n\n"
                    "Read `references/absent-after-tab-fence.md`.\n"
                ),
                "references/absent-after-tab-fence.md",
                5,
                "tab-indented list fence did not close or resume",
            ),
            id="list-tab-fence",
        ),
        pytest.param(
            (
                (
                    "- Outer\n"
                    "  - Inner\n\n"
                    "  Outer again\n\n"
                    "    Read `references/absent-nested-lazy.md`.\n"
                ),
                "references/absent-nested-lazy.md",
                6,
                "nested list ancestor was lost during lazy continuation",
            ),
            id="nested-list-lazy",
        ),
        pytest.param(
            (
                (
                    "- Outer\n"
                    "  - Inner\n"
                    "continued\n\n"
                    "      Read `references/absent-nested-inner-lazy.md`.\n"
                ),
                "references/absent-nested-inner-lazy.md",
                5,
                "nested list continuation was excluded as code",
            ),
            id="nested-list-inner-lazy",
        ),
        pytest.param(
            (
                "> [guide](\nreferences/absent-quoted-lazy.md)\n",
                "references/absent-quoted-lazy.md",
                2,
                "lazy block-quote continuation split a wrapped link",
            ),
            id="lazy-blockquote",
        ),
        pytest.param(
            (
                (
                    "- Item\n"
                    "***\n"
                    "    Read `references/indented-after-break.md`.\n\n"
                    "Read `references/absent-after-break.md`.\n"
                ),
                "references/absent-after-break.md",
                5,
                "thematic break did not end the list",
            ),
            id="thematic-break",
        ),
        pytest.param(
            (
                ">\tRead `references/absent-quote-tab.md`.\n",
                "references/absent-quote-tab.md",
                1,
                "tab after block quote marker was treated as indented code",
            ),
            id="quote-tab",
        ),
        pytest.param(
            (
                "- Example: `unfinished\n- Read `references/absent-list-item.md`.\n",
                "references/absent-list-item.md",
                2,
                "sibling list item inherited an unclosed code span",
            ),
            id="sibling-bullet",
        ),
        pytest.param(
            (
                (
                    "1. Example: `unfinished\n"
                    "2. Read `references/absent-ordered-item.md`.\n"
                ),
                "references/absent-ordered-item.md",
                2,
                "ordered list item inherited an unclosed code span",
            ),
            id="sibling-ordered",
        ),
        pytest.param(
            (
                "[guide]:\n  references/absent-wrapped-def.md\nRead [guide].\n",
                "references/absent-wrapped-def.md",
                1,
                "wrapped reference definition was not reported",
            ),
            id="wrapped-definition",
        ),
        pytest.param(
            (
                "- [guide]: references/absent-list-def.md\n  Read [guide].\n",
                "references/absent-list-def.md",
                1,
                "list-item reference definition was not reported",
            ),
            id="list-definition",
        ),
    ],
)
def test_excluded_blocks_resume_scanning_after_boundaries(
    missing_report: Callable[..., list[str]],
    case: tuple[str, str, int, str],
) -> None:
    """Indented code, list exits and continuations scan correctly."""
    markdown, reference, line, message = case
    _assert_missing(
        missing_report,
        markdown,
        _report_expected(reference, line=line),
        message,
    )


def test_scanning_resumes_after_a_bare_closing_fence(
    missing_report: Callable[..., list[str]],
) -> None:
    """A bare fence closes an example, while an info string stays content."""
    _assert_missing(
        missing_report,
        (
            "# First\n\n"
            "```markdown\n"
            "Read `references/missing-example.md`.\n"
            "```python\n"
            "Read `references/missing-info-line-example.md`.\n"
            "```\n"
            "Read `references/missing-after.md`.\n"
        ),
        _report_expected("references/missing-after.md", line=8),
        "reference after the closing fence was not reported",
    )


def test_quoted_fenced_examples_are_excluded(
    missing_report: Callable[..., list[str]],
) -> None:
    """Fences inside block quotes are excluded and scanning resumes."""
    report = missing_report(
        markdown=(
            "# First\n\n"
            "> ```markdown\n"
            "> Read `references/missing-quoted-example.md`.\n"
            "> ```\n"
            "> Read `references/missing-quoted-prose.md`.\n"
            "Read `references/missing-after-quote.md`.\n"
        ),
    )

    assert report == [
        _report_expected("references/missing-quoted-prose.md", line=6),
        _report_expected("references/missing-after-quote.md", line=7),
    ], "quoted fenced example was not excluded or scanning did not resume"


def test_blockquote_exit_closes_a_fenced_example(
    missing_report: Callable[..., list[str]],
) -> None:
    """A line ending a quoted fenced example is still scanned."""
    _assert_missing(
        missing_report,
        "> ```text\n> example\nRead `references/absent-after-quote-exit.md`.\n",
        _report_expected("references/absent-after-quote-exit.md", line=3),
        "line after block quote exit was not scanned",
    )


def test_backtick_in_backtick_fence_info_does_not_open_fence(
    missing_report: Callable[..., list[str]],
) -> None:
    """A backtick info string is a paragraph, not a backtick fence."""
    _assert_missing(
        missing_report,
        (
            "```example``` shows the syntax.\n"
            "Read `references/absent-after-invalid-fence.md`.\n"
        ),
        _report_expected("references/absent-after-invalid-fence.md", line=2),
        "invalid backtick fence hid a later reference",
    )


def test_tilde_fence_allows_backticks_in_info_string(
    missing_report: Callable[..., list[str]],
) -> None:
    """A tilde fence with a backtick in its info string remains a fence."""
    _assert_missing(
        missing_report,
        (
            "~~~example` info\n"
            "Read `references/hidden-tilde.md`.\n"
            "~~~\n"
            "Read `references/absent-after-tilde.md`.\n"
        ),
        _report_expected("references/absent-after-tilde.md", line=4),
        "tilde fence did not hide its fenced example",
    )


@pytest.mark.parametrize(
    ("markdown", "reference", "message"),
    [
        pytest.param(
            "See [the detailed\nguide](references/absent-wrapped.md).\n",
            "references/absent-wrapped.md",
            "wrapped link destination was not reported",
            id="link-label",
        ),
        pytest.param(
            "Example: `text\n` and `references/absent-wrapped-span.md`.\n",
            "references/absent-wrapped-span.md",
            "wrapped code span reference was not reported",
            id="code-span",
        ),
    ],
)
def test_wrapped_links_and_code_spans_are_scanned(
    missing_report: Callable[..., list[str]],
    markdown: str,
    reference: str,
    message: str,
) -> None:
    """Links and code spans wrapped onto a second line are parsed whole."""
    _assert_missing(
        missing_report,
        markdown,
        _report_expected(reference, line=2),
        message,
    )


def test_reference_like_line_inside_paragraph_is_not_a_definition(
    missing_report: Callable[..., list[str]],
) -> None:
    """A reference-like line cannot interrupt an open paragraph or code span."""
    report = missing_report(
        markdown="Example: `text\n[guide]: references/absent.md\n`.\n",
    )

    assert report == [], "reference-like line split an inline code span"


def test_non_one_ordered_marker_does_not_interrupt_paragraph(
    missing_report: Callable[..., list[str]],
) -> None:
    """An ordered marker other than 1 cannot interrupt paragraph text."""
    _assert_missing(
        missing_report,
        "Read `references/my\n2. guide.md`.\n",
        _report_expected("references/my 2. guide.md", line=1),
        "ordered marker split a wrapped code span",
    )


def test_quoted_definition_after_paragraph_is_checked(
    missing_report: Callable[..., list[str]],
) -> None:
    """A blockquote boundary flushes a paragraph before a definition."""
    _assert_missing(
        missing_report,
        "Intro\n> [guide]: references/absent-quoted-definition.md\n> Continued\n",
        _report_expected("references/absent-quoted-definition.md", line=2),
        "quoted definition after a paragraph was not reported",
    )


def test_wrapped_definition_title_is_not_scanned_as_prose(
    missing_report: Callable[..., list[str]],
) -> None:
    """A title line after a wrapped destination stays in the definition."""
    _assert_missing(
        missing_report,
        (
            "[guide]:\n"
            "  references/absent.md\n"
            '  "See `references/title-only.md`"\n'
            "Read [guide].\n"
        ),
        _report_expected("references/absent.md", line=1),
        "wrapped definition title leaked into prose",
    )


def test_paragraph_interrupting_list_leaves_block_quote(
    missing_report: Callable[..., list[str]],
) -> None:
    """A paragraph-interrupting list marker starts a new top-level list."""
    _assert_missing(
        missing_report,
        "> Quote\n- Item\n\n    Read `references/absent-list.md`.\n",
        _report_expected("references/absent-list.md", line=4),
        "list marker outside a block quote was retained inside it",
    )


def test_indented_marker_continues_quoted_paragraph_lazily(
    missing_report: Callable[..., list[str]],
) -> None:
    """An indented marker cannot open a list and continues the paragraph."""
    _assert_missing(
        missing_report,
        "> Example: `text\n    - ` and `references/absent.md`.\n",
        _report_expected("references/absent.md", line=2),
        "indented marker broke a lazily continued quoted paragraph",
    )


def test_list_indentation_is_relative_to_its_block_quote(
    missing_report: Callable[..., list[str]],
) -> None:
    """A fenced example in a quoted list is excluded across quote indents."""
    _assert_missing(
        missing_report,
        (
            "   > - ```text\n"
            ">   Read `references/inside-example.md`.\n"
            ">   ```\n"
            "> Read `references/absent-after.md`.\n"
        ),
        _report_expected("references/absent-after.md", line=4),
        "relative list indentation broke a quoted fence",
    )


@pytest.mark.parametrize("break_line", ["* * *", "- - -", "---", "___"])
def test_thematic_break_boundaries_preserve_prose_and_definitions(
    missing_report: Callable[..., list[str]],
    break_line: str,
) -> None:
    """A thematic break flushes prose and lets definitions start fresh."""
    markdown = (
        f"`unfinished\n{break_line}\nRead `references/absent-prose.md`.\n\n"
        f"`x\n{break_line}\n[g]: references/absent-def.md\n\n"
        f"`y\n{break_line}\n[h]:\n  references/absent-wrapped.md\n"
    )
    assert missing_report(markdown=markdown) == [
        _report_expected("references/absent-prose.md", line=3),
        _report_expected("references/absent-def.md", line=7),
        _report_expected("references/absent-wrapped.md", line=11),
    ], "thematic break did not act as a standalone block boundary"


def test_nested_list_tab_fence_is_excluded(
    missing_report: Callable[..., list[str]],
) -> None:
    """A fence in a tab-indented nested list item is excluded."""
    _assert_missing(
        missing_report,
        (
            "- -\t```text\n"
            "    Read `references/inside-nested-tab-fence.md`.\n"
            "    ```\n\n"
            "Read `references/absent-after-nested-tab-fence.md`.\n"
        ),
        _report_expected("references/absent-after-nested-tab-fence.md", line=5),
        "nested list tab fence did not exclude or resume",
    )


def test_escaped_quote_in_link_title_is_checked(
    missing_report: Callable[..., list[str]],
) -> None:
    """An escaped quote inside a link title does not end the title early."""
    _assert_missing(
        missing_report,
        'Read [guide](references/absent-title.md "a \\"quoted\\" title").\n',
        _report_expected("references/absent-title.md", line=1),
        "escaped quote in link title hid the destination",
    )


@pytest.mark.parametrize(
    ("markdown", "expected", "message"),
    [
        pytest.param(
            "Read `references/absent-first.md` and [b](references/absent-second.md).\n",
            [
                (
                    "first-skill/SKILL.md:1: references/absent-first.md resolves "
                    "to missing first-skill/references/absent-first.md"
                ),
                (
                    "first-skill/SKILL.md:1: references/absent-second.md resolves "
                    "to missing first-skill/references/absent-second.md"
                ),
            ],
            "references were not reported in source order",
            id="source-order",
        ),
        pytest.param(
            "Read `references/guide.md` and [g](references/absent-link.md).\n",
            [
                (
                    "first-skill/SKILL.md:1: references/absent-link.md resolves "
                    "to missing first-skill/references/absent-link.md"
                ),
            ],
            "existing inline path was not skipped in source order",
            id="existing-first",
        ),
    ],
)
def test_reference_diagnostics_follow_source_order(
    missing_report: Callable[..., list[str]],
    markdown: str,
    expected: list[str],
    message: str,
) -> None:
    """Diagnostics follow the order references appear in the source."""
    assert missing_report(markdown=markdown) == expected, message


def test_same_line_definition_consumes_following_title(
    missing_report: Callable[..., list[str]],
) -> None:
    """A title on the next line stays part of a same-line definition."""
    report = missing_report(
        markdown=(
            "[guide]: references/guide.md\n"
            '  "See `references/title-only.md`"\n'
            "\n"
            "Read [guide].\n"
        ),
    )

    assert report == [], "title leaked from a same-line reference definition"


def test_setext_heading_ends_a_paragraph(
    missing_report: Callable[..., list[str]],
) -> None:
    """A setext underline terminates the preceding heading paragraph."""
    _assert_missing(
        missing_report,
        "Title `unfinished\n===\nRead `references/absent.md`.\n",
        _report_expected("references/absent.md", line=3),
        "setext heading did not end the preceding paragraph",
    )


def test_standalone_setext_like_line_stays_prose(
    missing_report: Callable[..., list[str]],
) -> None:
    """An underline without preceding heading text remains ordinary prose."""
    _assert_missing(
        missing_report,
        "===\nRead `references/absent.md`.\n",
        _report_expected("references/absent.md", line=2),
        "standalone underline ended the paragraph",
    )


@pytest.mark.parametrize(
    "markdown",
    [
        "-     Read `references/example-list.md`.\n",
        ">     Read `references/example-quote.md`.\n",
    ],
    ids=["list-item", "block-quote"],
)
def test_indented_code_can_start_a_new_container(
    missing_report: Callable[..., list[str]],
    markdown: str,
) -> None:
    """Indented code as the first block in a container is excluded."""
    assert missing_report(markdown=markdown) == [], (
        "indented code at container start was scanned as prose"
    )


def test_reference_like_line_cannot_interrupt_a_paragraph(
    missing_report: Callable[..., list[str]],
) -> None:
    """A reference-like line continues a paragraph rather than starting one."""
    _assert_missing(
        missing_report,
        "Intro\n[guide]: references/guide.md\n    Read `references/absent.md`.\n",
        _report_expected("references/absent.md", line=3),
        "reference-like line interrupted a paragraph and hid a reference",
    )


def test_lazy_setext_like_line_continues_quoted_paragraph(
    missing_report: Callable[..., list[str]],
) -> None:
    """A lazy underline cannot form a setext heading in a block quote."""
    _assert_missing(
        missing_report,
        "> Title\n===\n    Read `references/absent.md`.\n",
        _report_expected("references/absent.md", line=3),
        "lazy setext-like line ended a quoted paragraph",
    )


def test_explicit_quoted_setext_underline_ends_heading(
    missing_report: Callable[..., list[str]],
) -> None:
    """An explicitly quoted underline ends the heading before indented code."""
    assert (
        missing_report(
            markdown="> Title\n> ===\n>     Read `references/absent.md`.\n",
        )
        == []
    ), "explicit setext heading did not hide indented code"


def test_multiline_definition_title_keeps_missing_destination(
    missing_report: Callable[..., list[str]],
) -> None:
    """A multiline title is part of the definition, not prose."""
    _assert_missing(
        missing_report,
        ('[guide]: references/absent.md "First line\nsecond line"\n\nRead [guide].\n'),
        _report_expected("references/absent.md", line=1),
        "multiline definition title hid the missing destination",
    )


def test_multiline_definition_title_path_is_not_scanned_as_prose(
    missing_report: Callable[..., list[str]],
) -> None:
    """A bundled path inside a multiline title is not a reference."""
    assert (
        missing_report(
            markdown=(
                '[guide]: references/guide.md "See `references/title-only.md`\n'
                'second line"\n\n'
                "Read [guide].\n"
            ),
        )
        == []
    ), "multiline title text leaked into prose"


def test_definition_title_line_keeps_indented_code_excluded(
    missing_report: Callable[..., list[str]],
) -> None:
    """A title line ends the definition so indented code stays excluded."""
    assert missing_report(
        markdown=(
            "[guide]: references/guide.md\n"
            '  "Guide"\n'
            "    Read `references/example.md`.\n"
            "\n"
            "Read `references/absent-after.md`.\n"
        ),
    ) == [
        (
            "first-skill/SKILL.md:5: references/absent-after.md resolves to "
            "missing first-skill/references/absent-after.md"
        )
    ], "definition title line did not preserve indented code exclusion"


def test_same_line_definition_title_keeps_missing_destination(
    missing_report: Callable[..., list[str]],
) -> None:
    """A same-line title definition ends before an adjacent paragraph."""
    _assert_missing(
        missing_report,
        '[guide]: references/absent.md "Guide"\nRead [guide].\n',
        _report_expected("references/absent.md", line=1),
        "same-line definition title hid the missing destination",
    )


def test_long_multiline_definition_title_keeps_missing_destination(
    missing_report: Callable[..., list[str]],
) -> None:
    """A title spanning more than eight lines stays one definition."""
    lines = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
    markdown = f'[guide]: references/absent.md "{"\n".join(lines)}"\nRead [guide].\n'
    _assert_missing(
        missing_report,
        markdown,
        _report_expected("references/absent.md", line=1),
        "long multiline title hid the missing destination",
    )


@pytest.mark.parametrize(
    ("title", "message"),
    [
        (
            '  "Title" trailing text\n',
            "invalid title hid the completed definition",
        ),
        (
            '  "unclosed title\n',
            "incomplete title hid the completed definition",
        ),
    ],
    ids=["invalid", "incomplete"],
)
def test_invalid_optional_title_keeps_missing_destination(
    missing_report: Callable[..., list[str]],
    title: str,
    message: str,
) -> None:
    """An invalid or incomplete optional title leaves the definition intact."""
    _assert_missing(
        missing_report,
        f"[guide]: references/absent.md\n{title}Read [guide].\n",
        _report_expected("references/absent.md", line=1),
        message,
    )


def test_invalid_optional_title_line_is_scanned_as_prose(
    missing_report: Callable[..., list[str]],
) -> None:
    """An invalid title-like line becomes prose after the definition."""
    assert missing_report(
        markdown=(
            "[guide]: references/guide.md\n"
            '  "Title" trailing `references/absent-title.md`\n'
            "Read [guide].\n"
        ),
    ) == [
        _report_expected("references/absent-title.md", line=2),
    ], "invalid title-like line was not reprocessed as prose"


@pytest.mark.parametrize(
    "definition",
    [
        "[note]:\n",
        '[guide]: references/guide.md "Unclosed\n',
    ],
    ids=["opener", "unclosed-title"],
)
def test_fence_after_pending_definition_scans_fence_content(
    missing_report: Callable[..., list[str]],
    definition: str,
) -> None:
    """A fence opener ends a pending definition and opens a fenced block."""
    assert missing_report(
        markdown=(
            f"{definition}"
            "~~~\n"
            "Read `references/absent.md`.\n"
            "~~~\n"
            "\n"
            "Read `references/absent-after.md`.\n"
        ),
    ) == [
        _report_expected("references/absent-after.md", line=6),
    ], "fence opener was absorbed into the pending definition"


def test_non_breaking_space_before_fence_does_not_open_fence(
    missing_report: Callable[..., list[str]],
) -> None:
    """A non-breaking space before tildes is not fence indentation."""
    _assert_missing(
        missing_report,
        (
            '[guide]: references/guide.md "Unclosed\n'
            "\u00a0~~~\n"
            "Read `references/absent.md`.\n"
            "~~~\n"
            "Read `references/absent-after.md`.\n"
        ),
        _report_expected("references/absent.md", line=3),
        "non-breaking space before fence opened a fenced block",
    )


def test_non_breaking_space_after_fence_does_not_close_fence(
    missing_report: Callable[..., list[str]],
) -> None:
    """A non-breaking space after tildes does not close a fence."""
    assert missing_report(
        markdown=(
            "~~~\n"
            "~~~\u00a0\n"
            "Read `references/example.md`.\n"
            "~~~\n"
            "Read `references/absent-after.md`.\n"
        ),
    ) == [
        _report_expected("references/absent-after.md", line=5),
    ], "non-breaking space after fence closed the fenced block early"


def test_non_breaking_space_before_title_leaves_definition_without_title(
    missing_report: Callable[..., list[str]],
) -> None:
    """A non-breaking-spaced quoted line is prose, not a definition title."""
    report = missing_report(
        markdown=(
            "[guide]: references/absent.md\n"
            '\u00a0"See `references/title-only.md`"\n'
            "Read [guide].\n"
        ),
    )

    assert report == [
        _report_expected("references/absent.md", line=1),
        _report_expected("references/title-only.md", line=2),
    ], "non-breaking space before a title hid the definition or the prose path"


def test_non_breaking_space_after_title_text_is_scanned_as_prose(
    missing_report: Callable[..., list[str]],
) -> None:
    """Trailing non-breaking space invalidates a same-line title."""
    _assert_missing(
        missing_report,
        '[guide]: references/guide.md "See `references/title-only.md`"\u00a0\n'
        "Read [guide].\n",
        _report_expected("references/title-only.md", line=1),
        "non-breaking space after a title hid the prose path",
    )


def test_non_breaking_space_line_ends_indented_code(
    missing_report: Callable[..., list[str]],
) -> None:
    """A non-breaking-space line is prose, not a blank line in indented code."""
    _assert_missing(
        missing_report,
        "    Read `references/example.md`.\n\u00a0\n    Read `references/absent.md`.\n",
        _report_expected("references/absent.md", line=3),
        "non-breaking-space line did not end indented code",
    )


def test_non_breaking_space_after_definition_colon_belongs_to_destination(
    missing_report: Callable[..., list[str]],
) -> None:
    """A non-breaking space after the colon starts the destination."""
    assert (
        missing_report(
            markdown="[guide]:\u00a0references/absent.md\n\n[guide]\n",
        )
        == []
    ), "non-breaking space after the definition colon was discarded"


def test_non_breaking_space_before_link_title_is_not_a_link(
    missing_report: Callable[..., list[str]],
) -> None:
    """A non-breaking space cannot separate a destination from its title."""
    assert (
        missing_report(
            markdown='[guide](<references/absent.md>\u00a0"title")\n',
        )
        == []
    ), "non-breaking space before a link title was accepted as a link"


def test_non_breaking_space_definition_keeps_indented_code_excluded(
    missing_report: Callable[..., list[str]],
) -> None:
    """A non-breaking destination does not consume following indented code."""
    assert missing_report(
        markdown=(
            "[guide]:\u00a0\n"
            "    Read `references/example.md`.\n"
            "\n"
            "Read `references/absent-after.md`.\n"
        ),
    ) == [
        _report_expected("references/absent-after.md", line=4),
    ], "non-breaking destination consumed following indented code"


def test_multiline_angle_destination_is_not_a_link(
    missing_report: Callable[..., list[str]],
) -> None:
    """A line ending inside an angle destination ignores only the outer link."""
    _assert_missing(
        missing_report,
        "See [bad](<references/example\n[real](references/absent.md)>).\n",
        _report_expected("references/absent.md", line=2),
        "multiline angle destination hid the inner link or reported the outer path",
    )


def test_backslash_space_does_not_hide_inner_link(
    missing_report: Callable[..., list[str]],
) -> None:
    """A backslash before a space does not escape it in a destination."""
    _assert_missing(
        missing_report,
        "See [bad](references/example\\ [real](references/absent.md)).\n",
        _report_expected("references/absent.md", line=1),
        "backslash-space destination hid the inner missing link",
    )


def test_unbalanced_parentheses_in_definition_destination_is_invalid(
    missing_report: Callable[..., list[str]],
) -> None:
    """A definition destination with unbalanced parentheses is not a definition."""
    assert (
        missing_report(
            markdown="[guide]: references/absent(broken.md\n\n[guide]\n",
        )
        == []
    ), "unbalanced definition destination was accepted as a definition"


@pytest.mark.parametrize(
    ("destination", "expected"),
    [
        ("references/missing\\(v2.md", "references/missing(v2.md"),
        ("references/missing\\(v2\\).md", "references/missing(v2).md"),
    ],
    ids=["escaped-opening", "escaped-opening-and-closing"],
)
def test_escaped_parentheses_in_definition_destination_are_checked(
    missing_report: Callable[..., list[str]],
    destination: str,
    expected: str,
) -> None:
    """Escaped parentheses do not unbalance a definition destination."""
    _assert_missing(
        missing_report,
        f"[guide]: {destination}\n\n[guide]\n",
        _report_expected(expected),
        "escaped parentheses in a definition destination hid the missing file",
    )


def test_existing_definition_destination_with_escaped_parentheses_resolves(
    missing_report: Callable[..., list[str]],
) -> None:
    """A definition destination with escaped parentheses resolves to a file."""
    assert (
        missing_report(
            markdown="[guide]: references/guide\\(v2\\).md\n\n[guide]\n",
            prepare=lambda root: _write_text(
                root / "first-skill/references/guide(v2).md",
                "# Guide\n",
            ),
        )
        == []
    ), "escaped parentheses in a definition destination were rejected"
