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
from skill_reference_support import (
    assert_missing as _assert_missing,
)
from skill_reference_support import (
    materialise_skill as _materialise_skill,
)
from skill_reference_support import (
    remove_companion_notes as _remove_companion_notes,
)
from skill_reference_support import (
    report_expected as _report_expected,
)
from skill_reference_support import (
    report_factory,
)
from skill_reference_support import (
    write_text as _write,
)

if TYPE_CHECKING:
    from collections.abc import Callable

ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ROOT / "skills"


@pytest.fixture
def missing_report(tmp_path: Path) -> Callable[..., list[str]]:
    """Return a factory that reports problems for a fixture skill tree."""
    return report_factory(tmp_path)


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


def _add_parenthesized_target(skills_root: Path) -> None:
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
        prepare=_add_parenthesized_target,
    )

    expected = _report_expected("references/absent(v2).md")
    assert report == [expected, expected], (
        "parenthesized link destinations were not resolved correctly"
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
        (
            'See [<span title="]">guide</span>](references/absent-html.md).\n',
            "references/absent-html.md",
        ),
        (
            "See [a <!-- ] --> b](references/absent-comment.md).\n",
            "references/absent-comment.md",
        ),
        ("Example: `[guide](references/absent-control.md)`.\n", None),
    ],
    ids=[
        "escaped-bracket",
        "code-span-bracket",
        "nested-bracket",
        "html-attribute-bracket",
        "html-comment-bracket",
        "inline-code-control",
    ],
)
def test_markdown_link_labels_handle_brackets_and_code(
    missing_report: Callable[..., list[str]],
    markdown: str,
    missing: str | None,
) -> None:
    """Link labels may contain escapes, code spans, HTML tags, or brackets."""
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


def test_nested_link_inside_link_label_is_not_an_outer_destination(
    missing_report: Callable[..., list[str]],
) -> None:
    """An outer link around another link is literal, so its destination is ignored."""
    assert (
        missing_report(
            markdown=(
                "[outer [inner](references/guide.md)](references/absent-outer.md)\n"
            ),
        )
        == []
    ), "outer link destination containing a link was reported"


def test_nested_link_destination_inside_link_label_is_reported(
    missing_report: Callable[..., list[str]],
) -> None:
    """The inner link destination inside a literal outer link is checked."""
    _assert_missing(
        missing_report,
        "[outer [inner](references/absent-inner.md)](references/guide.md)\n",
        _report_expected("references/absent-inner.md"),
        "nested link destination was not reported",
    )


@pytest.mark.parametrize(
    "markdown",
    [
        (
            "[before [text][pref] after](references/absent-outer.md)\n\n"
            "[ref]: references/guide.md\n"
        ),
        ("[before [ref] after](references/absent-outer.md)\n"),
        (
            '[<span title="[x]">ok</span>](references/absent-outer.md)\n\n'
            "[x]: references/guide.md\n"
        ),
        ("[<!-- [x] -->ok](references/absent-outer.md)\n\n[x]: references/guide.md\n"),
    ],
    ids=[
        "undefined-reference-label",
        "undefined-shortcut",
        "html-attribute-shortcut",
        "html-comment-shortcut",
    ],
)
def test_reference_link_labels_do_not_hide_outer_destination(
    missing_report: Callable[..., list[str]],
    markdown: str,
) -> None:
    """Only resolved nested reference links suppress their outer destination."""
    assert missing_report(markdown=markdown) == [
        _report_expected("references/absent-outer.md"),
    ], "inner reference label suppressed a valid outer link"


@pytest.mark.parametrize(
    "markdown",
    [
        (
            "[before [text][ref] after](references/absent-outer.md)\n\n"
            "[ref]: references/guide.md\n"
        ),
        (
            "[before [ref][] after](references/absent-outer.md)\n\n"
            "[ref]: references/guide.md\n"
        ),
        (
            "[before [x] after](references/absent-outer.md)\n\n"
            "[x]: references/guide.md\n"
        ),
    ],
    ids=["full-reference-link", "collapsed-reference-link", "single-character-label"],
)
def test_nested_resolved_reference_link_is_not_an_outer_destination(
    missing_report: Callable[..., list[str]],
    markdown: str,
) -> None:
    """Resolved nested reference links are links, so their outer link is literal."""
    assert missing_report(markdown=markdown) == [], (
        "outer link destination around a resolved reference link was reported"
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
            "Read [`references/absent-label.md`][guide].\n",
            "unresolved reference-link label was treated as a separate path",
        ),
        (
            (
                "Read [`references/absent-label.md`][guide].\n\n"
                "[guide]: references/guide.md\n"
            ),
            "resolved reference-link label was treated as a separate path",
        ),
        (
            (
                "Read [`references/absent-label.md`][]\n\n"
                "[`references/absent-label.md`]: references/guide.md\n"
            ),
            "collapsed reference-link label was treated as a separate path",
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
    ids=[
        "link-label",
        "reference-link-label",
        "resolved-reference-link-label",
        "collapsed-reference-link-label",
        "inline-code-example",
        "escaped-opening-bracket",
    ],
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


def _add_hex_target(skills_root: Path) -> None:
    """Create a bundled target named by a hexadecimal character reference."""
    _write(skills_root / "first-skill/references/a.md", "# A\n")


def test_markdown_destinations_decode_uppercase_hex_references(
    missing_report: Callable[..., list[str]],
) -> None:
    """Both hexadecimal marker spellings decode in inline and definition links."""
    report = missing_report(
        markdown=(
            "Read [upper](references/&#X61;.md), "
            "[lower](references/&#x61;.md), and [guide].\n\n"
            "[guide]: references/&#X61;.md\n"
        ),
        prepare=_add_hex_target,
    )

    assert report == [], "uppercase hexadecimal reference was not decoded"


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
        "[project]: docs/output.md\n"
        "[bare]: missing-bare-relative.md\n"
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


@pytest.mark.parametrize(
    ("destination", "expected"),
    [
        ("references/missing\\(v2.md", "references/missing(v2.md"),
        ("references/missing\\(v2\\).md", "references/missing(v2).md"),
        ("<references/missing\\>v2.md>", "references/missing>v2.md"),
        ("<references/missing\\<v2.md>", "references/missing<v2.md"),
    ],
    ids=[
        "escaped-parenthesis",
        "escaped-parentheses",
        "escaped-closing-angle",
        "escaped-opening-angle",
    ],
)
def test_escaped_definition_destination_is_checked(
    missing_report: Callable[..., list[str]],
    destination: str,
    expected: str,
) -> None:
    """Escaped punctuation does not hide a missing definition destination."""
    _assert_missing(
        missing_report,
        f"[guide]: {destination}\n\n[guide]\n",
        _report_expected(expected),
        "escaped punctuation in a definition destination hid the missing file",
    )


@pytest.mark.parametrize(
    ("destination", "target"),
    [
        ("references/guide\\(v2\\).md", "references/guide(v2).md"),
        ("<references/guide\\>v2.md>", "references/guide>v2.md"),
        ("<references/guide\\<v2.md>", "references/guide<v2.md"),
    ],
    ids=["escaped-parentheses", "escaped-closing-angle", "escaped-opening-angle"],
)
def test_existing_definition_destination_with_escapes_resolves(
    missing_report: Callable[..., list[str]],
    destination: str,
    target: str,
) -> None:
    """A definition destination with escaped punctuation resolves to a file."""
    assert (
        missing_report(
            markdown=f"[guide]: {destination}\n\n[guide]\n",
            prepare=lambda root: _write(root / "first-skill" / target, "# Guide\n"),
        )
        == []
    ), "escaped punctuation in a definition destination was rejected"


@pytest.mark.parametrize(
    "destination",
    [
        "<references/absent<broken.md>",
        "<references/absent>broken.md>",
    ],
    ids=["unescaped-opening-angle", "unescaped-closing-angle"],
)
def test_unescaped_angle_brackets_in_definition_destination_are_invalid(
    missing_report: Callable[..., list[str]],
    destination: str,
) -> None:
    """Unescaped angle brackets inside a definition destination are invalid."""
    assert (
        missing_report(
            markdown=f"[guide]: {destination}\n\n[guide]\n",
        )
        == []
    ), "unescaped angle bracket was accepted inside a definition destination"


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(
            (
                "[guide]: <references/absent(v2.md>\n\n[guide]\n",
                "references/absent(v2.md",
                1,
                "angle definition destination rejected unbalanced parentheses",
            ),
            id="angle-unbalanced-parentheses",
        ),
        pytest.param(
            (
                "[guide]: references/guide.md (See `references/absent.md`))\n",
                "references/absent.md",
                1,
                "malformed parenthesized title hid its prose reference",
            ),
            id="extra-title-parenthesis",
        ),
        pytest.param(
            (
                (
                    '[guide]: references/guide.md "title" extra\n'
                    "    Read `references/absent.md`.\n"
                ),
                "references/absent.md",
                2,
                "invalid definition candidate hid indented prose",
            ),
            id="invalid-definition-paragraph",
        ),
        pytest.param(
            (
                "[guide]:\n    Read `references/absent.md`.\n",
                "references/absent.md",
                2,
                "incomplete definition candidate hid indented prose",
            ),
            id="incomplete-definition-paragraph",
        ),
    ],
)
def test_definition_prose_and_angle_destination_fixtures(
    missing_report: Callable[..., list[str]],
    case: tuple[str, str, int, str],
) -> None:
    """Angle destination and malformed definition prose follow CommonMark."""
    markdown, expected, line, message = case
    _assert_missing(
        missing_report,
        markdown,
        _report_expected(expected, line=line),
        message,
    )


@pytest.mark.parametrize(
    "markdown",
    [
        ("[guide]: references/guide.md (See `references/title-only.md`)\n\n[guide]\n"),
        (
            "[guide]: references/guide.md "
            "(See \\(x\\) `references/title-only.md`)\n\n[guide]\n"
        ),
    ],
    ids=["parenthesized-title", "escaped-parentheses"],
)
def test_valid_definition_title_hides_reference(
    missing_report: Callable[..., list[str]],
    markdown: str,
) -> None:
    """A valid definition title is not scanned as prose."""
    assert missing_report(markdown=markdown) == [], "definition title leaked into prose"
