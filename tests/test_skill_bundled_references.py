"""Contract: bundled skill references resolve to shipped files.

Skills ship guidance in Markdown beside their ``SKILL.md`` manifests. The check
rejects installation-specific paths and missing bundled references in shipped
skills, including reference-style and inline Markdown links.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from skill_bundled_reference_scan import (
    missing_bundled_problems,
    prohibited_prefix_problems,
)

if TYPE_CHECKING:
    from collections.abc import Callable

ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ROOT / "skills"


def _write(path: Path, text: str) -> None:
    """Create parent directories and write UTF-8 text to a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _materialise_skill(skills_root: Path) -> Path:
    """Write a valid skill tree with local and companion references."""
    skill = skills_root / "first-skill"
    companion = skills_root / "companion"
    _write(skill / "SKILL.md", "# First\n\nRead `references/guide.md`.\n")
    _write(
        skill / "references/guide.md",
        "# Guide\n\nRead `../SKILL.md` and "
        "[the guide](../references/guide.md#guide).\n",
    )
    _write(companion / "SKILL.md", "# Companion\n\nRead `references/notes.md`.\n")
    _write(companion / "references/notes.md", "# Notes\n")
    return skill


@pytest.fixture
def missing_report(tmp_path: Path) -> Callable[..., list[str]]:
    """Return a factory that reports problems for a fixture skill tree."""

    def report(
        *,
        markdown: str | None = None,
        prepare: Callable[[Path], None] | None = None,
    ) -> list[str]:
        """Write a fixture skill tree and return its reference problems."""
        skills_root = tmp_path / "skills"
        skill = _materialise_skill(skills_root)
        if prepare is not None:
            prepare(skills_root)
        if markdown is not None:
            _write(skill / "SKILL.md", markdown)
        return missing_bundled_problems(skills_root)

    return report


def _report_expected(report: str, line: int = 1) -> str:
    """Return the expected diagnostic for one missing reference."""
    missing = report if Path(report).suffix else f"{report}.md"
    return (
        f"first-skill/SKILL.md:{line}: {report} resolves to missing "
        f"first-skill/{missing}"
    )


def _assert_missing(
    missing_report: Callable[..., list[str]],
    markdown: str,
    expected: str,
    message: str,
) -> None:
    """Assert that markdown reports exactly the expected missing reference."""
    assert missing_report(markdown=markdown) == [expected], message


def _remove_companion_notes(skills_root: Path) -> None:
    """Remove the companion reference while keeping its manifest valid."""
    _write(skills_root / "companion/SKILL.md", "# Companion\n")
    (skills_root / "companion/references/notes.md").unlink()


def test_no_skill_uses_the_installation_specific_prefix() -> None:
    """No shipped skill Markdown refers to the /mnt/skills/ prefix."""
    assert prohibited_prefix_problems(SKILLS_ROOT) == [], (
        "shipped skills use the prohibited prefix"
    )


def test_every_bundled_reference_resolves_to_a_shipped_file() -> None:
    """Every bundled reference under skills/ names an existing file."""
    assert missing_bundled_problems(SKILLS_ROOT) == [], (
        "shipped skills contain a missing bundled reference"
    )


def test_the_fixture_tree_satisfies_the_contract(tmp_path: Path) -> None:
    """A complete skill fixture has no prohibited or missing reference."""
    skills_root = tmp_path / "skills"
    _materialise_skill(skills_root)

    assert prohibited_prefix_problems(skills_root) == [], (
        "fixture uses the prohibited prefix"
    )
    assert missing_bundled_problems(skills_root) == [], (
        "fixture contains a missing bundled reference"
    )


@pytest.mark.parametrize(
    ("markdown", "reference", "message"),
    [
        pytest.param(
            "Read `references/absent.md`.\n",
            "references/absent.md",
            "missing local reference was not reported",
            id="local",
        ),
        pytest.param(
            "Read the bundled `assets/template.md`.\n",
            "assets/template.md",
            "missing bundled asset reference was not reported",
            id="bundled-asset",
        ),
    ],
)
def test_a_missing_inline_bundled_reference_is_reported(
    missing_report: Callable[..., list[str]],
    markdown: str,
    reference: str,
    message: str,
) -> None:
    """An inline references/ or assets/ path that does not exist is reported."""
    _assert_missing(missing_report, markdown, _report_expected(reference), message)


def test_a_missing_companion_skill_reference_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """An inline ../ path into a companion skill must resolve inside skills/."""
    report = missing_report(
        markdown="Read `../companion/references/notes.md`.\n",
        prepare=_remove_companion_notes,
    )

    assert report == [
        (
            "first-skill/SKILL.md:1: ../companion/references/notes.md resolves to "
            "missing companion/references/notes.md"
        )
    ], "missing companion-skill reference was not reported"


@pytest.mark.parametrize(
    "markdown",
    [
        "See [the guide](references/absent.md).\n",
        "See [the guide](<references/absent.md>).\n",
    ],
    ids=["plain", "angle-bracketed"],
)
def test_a_missing_markdown_link_destination_is_reported(
    missing_report: Callable[..., list[str]], markdown: str
) -> None:
    """A qualified Markdown link to a missing bundled file is reported."""
    _assert_missing(
        missing_report,
        markdown,
        _report_expected("references/absent.md"),
        "missing Markdown link destination was not reported",
    )


def _add_parenthesised_target(skills_root: Path) -> None:
    """Create a bundled guide whose name contains parentheses."""
    _write(skills_root / "first-skill/references/guide(v2).md", "# Guide\n")


def test_markdown_link_destinations_handle_parentheses(
    missing_report: Callable[..., list[str]],
) -> None:
    """Balanced and escaped parentheses resolve to the named target."""
    report = missing_report(
        markdown=(
            "See [balanced](references/guide(v2).md), "
            "[escaped](references/guide\\(v2\\).md), "
            "[missing](references/absent(v2).md), and "
            "[missing escaped](references/absent\\(v2\\).md).\n"
        ),
        prepare=_add_parenthesised_target,
    )

    expected = _report_expected("references/absent(v2).md")
    assert report == [expected, expected], (
        "parenthesised link destinations were not resolved correctly"
    )


@pytest.mark.parametrize(
    ("markdown", "missing"),
    [
        (
            "See [a \\] b](references/absent-escaped.md).\n",
            "references/absent-escaped.md",
        ),
        ("See [a `]` b](references/absent-code.md).\n", "references/absent-code.md"),
        (
            "See [a [b] c](references/absent-nested.md).\n",
            "references/absent-nested.md",
        ),
        ("Example: `[guide](references/absent-control.md)`.\n", None),
    ],
    ids=[
        "escaped-bracket",
        "code-span-bracket",
        "nested-bracket",
        "inline-code-control",
    ],
)
def test_markdown_link_labels_handle_brackets_and_code(
    missing_report: Callable[..., list[str]],
    markdown: str,
    missing: str | None,
) -> None:
    """Link labels may contain escapes, code spans, or nested brackets."""
    report = missing_report(markdown=markdown)
    expected = [] if missing is None else [_report_expected(missing)]
    assert report == expected, "link label bracket handling was incorrect"


def test_escaped_reference_definition_label_is_checked(
    missing_report: Callable[..., list[str]],
) -> None:
    """An escaped bracket inside a reference-definition label is supported."""
    _assert_missing(
        missing_report,
        "[a \\] b]: references/absent.md\n",
        _report_expected("references/absent.md"),
        "escaped reference-definition label was not checked",
    )


def _add_percent_targets(skills_root: Path) -> None:
    """Create files with decoded spaces and literal percent-encoded names."""
    references = skills_root / "first-skill/references"
    _write(references / "my guide.md", "# Guide\n")
    _write(references / "hash#name.md", "# Hash\n")
    _write(references / "literal%20name.md", "# Literal\n")


def test_percent_encoded_markdown_paths_are_decoded(
    missing_report: Callable[..., list[str]],
) -> None:
    """Markdown paths decode percent escapes; inline code paths remain literal."""
    report = missing_report(
        markdown=(
            "See [space](references/my%20guide.md), "
            "[hash](references/hash%23name.md), and "
            "`references/literal%20name.md`.\n"
        ),
        prepare=_add_percent_targets,
    )

    assert report == [], "percent-encoded path decoding was incorrect"


def test_missing_percent_encoded_markdown_path_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """A missing percent-encoded link reports its decoded target."""
    report = missing_report(
        markdown="See [space](references/absent%20file.md).\n",
    )

    assert report == [
        (
            "first-skill/SKILL.md:1: references/absent%20file.md resolves to "
            "missing first-skill/references/absent file.md"
        )
    ], "decoded missing target was not reported"


def _add_hash_target(skills_root: Path) -> None:
    """Create a bundled file whose name contains a hash."""
    _write(skills_root / "first-skill/references/hash#name.md", "# Hash\n")


def test_inline_path_with_hash_is_literal(
    missing_report: Callable[..., list[str]],
) -> None:
    """An inline path containing a hash resolves literally."""
    report = missing_report(
        markdown="Read `references/hash#name.md`.\n",
        prepare=_add_hash_target,
    )

    assert report == [], "literal inline hash path was truncated"


def test_missing_inline_path_with_hash_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """A missing inline path containing a hash reports the full literal path."""
    _assert_missing(
        missing_report,
        "Read `references/absent#name.md`.\n",
        _report_expected("references/absent#name.md"),
        "missing literal inline hash path was not reported",
    )


def test_missing_image_inside_link_label_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """An image destination nested inside a link label is checked."""
    _assert_missing(
        missing_report,
        "[![Diagram](assets/absent.png)](references/guide.md)\n",
        _report_expected("assets/absent.png"),
        "nested image destination was not reported",
    )


def _replace_guide_with_manifest_fragments(skills_root: Path) -> None:
    """Replace the guide with manifest links carrying fragments."""
    _write(
        skills_root / "first-skill/references/guide.md",
        (
            "Read [guide](SKILL.md#usage), [root](../SKILL.md#usage), "
            "and `SKILL.md#usage`.\n"
        ),
    )


def test_manifest_fragments_resolve_by_reference_kind(
    missing_report: Callable[..., list[str]],
) -> None:
    """Fragments are stripped before classifying or resolving manifests."""
    report = missing_report(prepare=_replace_guide_with_manifest_fragments)

    assert report == [
        (
            "first-skill/references/guide.md:1: SKILL.md#usage resolves to "
            "missing first-skill/references/SKILL.md"
        )
    ], "fragment-bearing manifest references resolved incorrectly"


@pytest.mark.parametrize(
    ("markdown", "message"),
    [
        (
            "Read [`references/absent-label.md`](../companion/references/notes.md).\n",
            "link label was treated as a separate path",
        ),
        (
            "Example: `[guide](references/absent.md)`.\n",
            "inline code example was treated as a Markdown link",
        ),
        (
            "Example: \\[guide](references/absent.md).\n",
            "escaped opening bracket started a link",
        ),
    ],
    ids=["link-label", "inline-code-example", "escaped-opening-bracket"],
)
def test_excluded_markdown_constructs_do_not_report_missing(
    missing_report: Callable[..., list[str]], markdown: str, message: str
) -> None:
    """Labels, inline examples, and escaped brackets do not yield false positives."""
    report = missing_report(markdown=markdown)

    assert report == [], message


def _add_decoded_targets(skills_root: Path) -> None:
    """Create files named with literal ampersand and semicolon text."""
    references = skills_root / "first-skill/references"
    _write(references / "guide&notes.md", "# Notes\n")
    _write(references / "guide&notit;.md", "# Literal\n")


def test_markdown_destinations_decode_references_and_escapes(
    missing_report: Callable[..., list[str]],
) -> None:
    """Markdown character references and escapes resolve to the named file."""
    report = missing_report(
        markdown=(
            "Read [entity](<references/guide&amp;notes.md>), "
            "[escaped](references/guide\\&notes.md), and "
            "[literal](references/guide&notit;.md).\n"
        ),
        prepare=_add_decoded_targets,
    )

    assert report == [], "decoded Markdown destination was reported as missing"


def test_an_escaped_backtick_does_not_open_a_code_span(
    missing_report: Callable[..., list[str]],
) -> None:
    """An escaped backtick leaves the following link in the reference scan."""
    _assert_missing(
        missing_report,
        "Example: \\` [guide](references/absent.md) and `literal`.\n",
        _report_expected("references/absent.md"),
        "link after an escaped backtick was not reported",
    )


def test_a_closing_backtick_run_must_match_the_opening_length(
    missing_report: Callable[..., list[str]],
) -> None:
    """A longer backtick run does not close a shorter code span."""
    _assert_missing(
        missing_report,
        "Example: ``code ``` sample`` [guide](references/absent.md) `tail`.\n",
        _report_expected("references/absent.md"),
        "link after a mismatched backtick run was not reported",
    )


def test_reference_style_link_destination_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """A qualified reference-style link definition is checked."""
    _assert_missing(
        missing_report,
        "See [the guide][guide].\n\n[guide]: references/absent.md\n",
        _report_expected("references/absent.md", line=3),
        "missing reference-style link destination was not reported",
    )


def test_reference_like_prose_still_scans_inline_links(
    missing_report: Callable[..., list[str]],
) -> None:
    """Trailing prose makes a reference-like line a paragraph, not a definition."""
    _assert_missing(
        missing_report,
        "[note]: references/guide.md and [guide](references/absent.md).\n",
        _report_expected("references/absent.md"),
        "inline link after reference-like prose was not reported",
    )


def test_reference_title_with_escaped_quote_is_checked(
    missing_report: Callable[..., list[str]],
) -> None:
    """A reference definition title may contain an escaped quote."""
    _assert_missing(
        missing_report,
        '[guide]: references/absent.md "a \\"quoted\\" title"\n',
        _report_expected("references/absent.md"),
        "reference definition with escaped title quote was not reported",
    )


def test_footnote_content_is_scanned_for_references(
    missing_report: Callable[..., list[str]],
) -> None:
    """A footnote body is not mistaken for a reference definition."""
    _assert_missing(
        missing_report,
        "A note.[^1]\n\n[^1]: Read [guide](references/absent.md).\n",
        _report_expected("references/absent.md", line=3),
        "link inside a footnote was not reported",
    )


def test_markdown_links_resolve_from_their_source_document(
    missing_report: Callable[..., list[str]],
) -> None:
    """A Markdown link resolves from the document that contains it."""
    assert missing_report() == [], "valid Markdown link was reported as missing"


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


@pytest.mark.parametrize(
    ("markdown", "reference", "message"),
    [
        pytest.param(
            "- Example: `unfinished\n- Read `references/absent-list-item.md`.\n",
            "references/absent-list-item.md",
            "sibling list item inherited an unclosed code span",
            id="bullet",
        ),
        pytest.param(
            "1. Example: `unfinished\n2. Read `references/absent-ordered-item.md`.\n",
            "references/absent-ordered-item.md",
            "ordered list item inherited an unclosed code span",
            id="ordered",
        ),
    ],
)
def test_sibling_list_items_start_a_new_list_item(
    missing_report: Callable[..., list[str]],
    markdown: str,
    reference: str,
    message: str,
) -> None:
    """A sibling list item starts a block before inline parsing."""
    _assert_missing(
        missing_report,
        markdown,
        _report_expected(reference, line=2),
        message,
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


def test_wrapped_reference_definition_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """A reference definition wrapped before its destination is checked."""
    _assert_missing(
        missing_report,
        "[guide]:\n  references/absent.md\nRead [guide].\n",
        _report_expected("references/absent.md", line=1),
        "wrapped reference definition was not reported",
    )


def test_list_item_reference_definition_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """A reference definition on a list-item line is checked."""
    _assert_missing(
        missing_report,
        "- [guide]: references/absent.md\n  Read [guide].\n",
        _report_expected("references/absent.md", line=1),
        "list-item reference definition was not reported",
    )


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


def _add_wrapped_filename_target(skills_root: Path) -> None:
    """Create a bundled guide whose name contains a space."""
    _write(skills_root / "first-skill/references/my guide.md", "# Guide\n")


def test_wrapped_code_span_path_normalizes_line_breaks(
    missing_report: Callable[..., list[str]],
) -> None:
    """A wrapped code-span path joins with a space and resolves."""
    report = missing_report(
        markdown="Read `references/my\nguide.md`.\n",
        prepare=_add_wrapped_filename_target,
    )

    assert report == [], "wrapped code-span path was not normalized"


def test_code_span_surrounding_spaces_are_removed(
    missing_report: Callable[..., list[str]],
) -> None:
    """CommonMark strips one surrounding space from a code-span token."""
    _assert_missing(
        missing_report,
        "Read ` references/absent-spaced.md `.\n",
        _report_expected("references/absent-spaced.md"),
        "surrounding code-span spaces were not stripped",
    )


def test_a_prohibited_prefix_is_reported(tmp_path: Path) -> None:
    """An installation-specific /mnt/skills/ path is reported with its line."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "Read `/mnt/skills/user/first-skill/references/guide.md`.\n",
    )

    assert prohibited_prefix_problems(skills_root) == [
        "first-skill/SKILL.md:1: uses prohibited path prefix /mnt/skills/"
    ], "prohibited prefix was not reported"


def test_examples_project_paths_urls_and_external_template_are_ignored(
    tmp_path: Path,
) -> None:
    """Examples and non-bundled paths do not fail the bundled reference check."""
    skills_root = tmp_path / "skills"
    skill = _materialise_skill(skills_root)
    _write(
        skill / "SKILL.md",
        "# First\n\n"
        "```markdown\n"
        "Read `references/missing-example.md`.\n"
        "```\n\n"
        "````markdown\n"
        "```markdown\n"
        "Read `references/missing-nested-example.md`.\n"
        "```\n"
        "Read `references/still-nested-example.md`.\n"
        "````\n\n"
        "Project paths: `docs/output.md` and [guide](docs/output.md).\n"
        "Supporting doc: `../../../docs/absent.md`.\n"
        "External: [site](https://example.com/references/missing.md).\n"
        "Manifest: [manifest](https://example.com/SKILL.md).\n",
    )
    _write(
        skills_root / "tech-design-doc/references/architecture-contract.md",
        "Read the installed `execplans` skill and `references/execplan-template.md`.\n",
    )

    assert missing_bundled_problems(skills_root) == [], (
        "excluded reference was reported as missing"
    )
