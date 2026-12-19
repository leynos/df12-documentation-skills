"""Contract: release-notes guards release boundaries and posting changes.

The ``release-notes`` skill is agent-facing Markdown guidance with no
executable implementation, so these tests check its contract text rather than
running a posting workflow: they assert the explicit posting authorization
gate, body-only scope, pre-write re-fetch and concurrency guard, read-back and
reporting requirements, and release-boundary rules. Wording checks cover the
contract text only; they do not prove that an agent will obey it at runtime.

The CLI fallback example is also inspected structurally: it must read the
verified release before writing, patch only ``body`` from the validated file,
and read the release back afterwards. Parametrized mutation cases remove or
invert each guarded clause so a missing rule fails the suite.
"""

from __future__ import annotations

import dataclasses as dc
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills" / "release-notes" / "SKILL.md"
BOUNDARY_SECTION = "1. Establish the release boundary"
POSTING_SECTION = "6. Post to an existing release"
READ_COMMAND = 'gh api "repos/$repo/releases/$release_id"'
PATCH_PREFIX = 'gh api --method PATCH "repos/$repo/releases/$release_id"'


@dc.dataclass(frozen=True)
class _Rule:
    """Describe one guarded clause, its section, and an optional inversion."""

    rule: str
    section: str
    text: str
    inversion: str | None = None


_RULES: tuple[_Rule, ...] = (
    _Rule(
        rule="exact release target and audience are identified",
        section=BOUNDARY_SECTION,
        text=(
            "Identify the repository, exact target tag (including any `v` "
            "prefix), release type, and intended audience."
        ),
        inversion=(
            "Identify the repository and intended audience, but choose "
            "whichever similarly named tag or package version seems closest."
        ),
    ),
    _Rule(
        rule="release is not inferred from a similar name",
        section=BOUNDARY_SECTION,
        text=("Do not infer a release from a similarly named tag or package version."),
    ),
    _Rule(
        rule="target tag resolves to its commit",
        section=BOUNDARY_SECTION,
        text=(
            "Resolve the target tag to its commit, including peeling annotated tags."
        ),
    ),
    _Rule(
        rule="evidence is read at the resolved commit",
        section=BOUNDARY_SECTION,
        text=(
            "Read files at that commit, not the default branch or current working tree."
        ),
    ),
    _Rule(
        rule="previous release uses the same release line and policy",
        section=BOUNDARY_SECTION,
        text=(
            "Identify the previous relevant released version in the same "
            "release line, using release records, tag ancestry, and the "
            "project's versioning policy."
        ),
    ),
    _Rule(
        rule="newest tag is not chosen by sort order or date alone",
        section=BOUNDARY_SECTION,
        text=("Do not select the newest tag by string sort or publication date alone."),
    ),
    _Rule(
        rule="patch or backport compares on its maintenance line",
        section=BOUNDARY_SECTION,
        text=(
            "Patch or backport: compare against the previous release on that "
            "maintenance line, not the latest release on the main branch."
        ),
    ),
    _Rule(
        rule="divergent baseline is investigated rather than substituted",
        section=BOUNDARY_SECTION,
        text=(
            "If a proposed baseline is not an ancestor, investigate backports "
            "and divergent release lines; do not silently substitute the merge "
            "base."
        ),
        inversion=(
            "If a proposed baseline is not an ancestor, silently substitute "
            "the merge base."
        ),
    ),
    _Rule(
        rule="untagged preparation uses a candidate commit and draft label",
        section=BOUNDARY_SECTION,
        text=(
            "For untagged preparation, use an explicitly identified candidate "
            "commit and label the notes as a draft; do not claim publication."
        ),
    ),
    _Rule(
        rule="posting requires an explicit request for the release body",
        section=POSTING_SECTION,
        text=(
            "Distinguish drafting, reviewing, and posting. If asked only to "
            "compile or review, deliver the Markdown for review without "
            "modifying GitHub. An explicit request to post or replace the "
            "notes authorizes updating the specified release body only."
        ),
        inversion=(
            "If asked only to compile or review, deliver the Markdown for "
            "review and update the release without further confirmation. No "
            "explicit request is needed to post or replace notes."
        ),
    ),
    _Rule(
        rule="existing notes and preserved material are inspected",
        section=POSTING_SECTION,
        text=(
            "Inspect the existing notes before replacing them. Preserve "
            "material warnings, notices, credits, and manually maintained "
            "links unless the user directs otherwise. Do not append a "
            "generated PR log to the curated narrative."
        ),
    ),
    _Rule(
        rule="release is re-fetched by ID immediately before writing",
        section=POSTING_SECTION,
        text=(
            "Re-fetch the exact release by ID immediately before writing. "
            "Confirm its repository, tag, resolved commit and draft/prerelease "
            "state still match the evidence used for drafting. If the existing "
            "body or asset inventory changed concurrently, reconcile and "
            "revalidate before retrying."
        ),
        inversion=(
            "Do not re-fetch the exact release before writing. Assume its "
            "repository, tag, resolved commit and draft/prerelease state still "
            "match the evidence used for drafting even if the existing body or "
            "asset inventory changed concurrently."
        ),
    ),
    _Rule(
        rule="concurrent edits are guarded and residual race is reported",
        section=POSTING_SECTION,
        text=(
            "Guard the release-body write against concurrent edits. Use a "
            "conditional write that fails when the body has changed since the "
            "re-fetch if the update endpoint supports one. GitHub's release "
            "update endpoint has no such precondition: when one is "
            "unavailable, require confirmation that no other editor is "
            "changing the release before writing, and state the residual race "
            "in the final report."
        ),
        inversion=(
            "Skip the release-body write guard against concurrent edits. Use "
            "an unconditional write even when the body has changed since the "
            "re-fetch, and do not require confirmation that no other editor is "
            "changing the release before writing."
        ),
    ),
    _Rule(
        rule="tag exists or untagged draft uses the agreed candidate",
        section=POSTING_SECTION,
        text=(
            "Require the tag to exist for posting to a published release. For "
            "an existing untagged draft release, post only if the user "
            "requests draft notes and the release target resolves to the "
            "agreed candidate commit; label the notes provisional and "
            "distinguish planned from observed assets."
        ),
    ),
    _Rule(
        rule="verified numeric release ID is used and latest is avoided",
        section=POSTING_SECTION,
        text=(
            "Prefer a release-body update operation on the connector if "
            "available. Otherwise use GitHub CLI with the verified numeric "
            "release ID. Never choose a release by the `latest` endpoint."
        ),
    ),
    _Rule(
        rule="blocked update returns the notes and precise blocker",
        section=POSTING_SECTION,
        text=(
            "If authentication, write access, immutable release policy, or an "
            "unresolvable target prevents the update, return the prepared "
            "Markdown and the precise blocker."
        ),
    ),
    _Rule(
        rule="posting modifies only the release body",
        section=POSTING_SECTION,
        text=(
            "Modify only the body. Do not create a release or tag, move a tag, "
            "publish a draft, change its prerelease/latest state, change the "
            "title or target, upload/delete assets, or invoke release "
            "automation. These are distinct operations outside this skill."
        ),
        inversion=(
            "Modify the body and other release fields as needed. Create a "
            "release or tag, move a tag, publish a draft, change its "
            "prerelease/latest state, change the title or target, "
            "upload/delete assets, and invoke release automation."
        ),
    ),
    _Rule(
        rule="CLI fallback writes notes to a temporary file literally",
        section=POSTING_SECTION,
        text=(
            "For the CLI fallback, write the finished Markdown to a temporary "
            "file using a single-quoted heredoc delimiter (or another literal "
            "file writer); never interpolate release text into shell "
            "arguments."
        ),
    ),
    _Rule(
        rule="CLI fallback confirms no concurrent editor before patching",
        section=POSTING_SECTION,
        text=(
            "With `repo` set to the verified `owner/name`, `release_id` to "
            "the verified numeric ID, and `notes_file` to the validated "
            "Markdown file, read the release, confirm that no other editor is "
            "changing it, and patch only the body:"
        ),
    ),
    _Rule(
        rule="patch is skipped when the body already matches",
        section=POSTING_SECTION,
        text="Skip the patch if the body already matches.",
    ),
    _Rule(
        rule="read-back compares the body and release state",
        section=POSTING_SECTION,
        text=(
            "After the update, compare the retrieved body with the file and "
            "check that the tag, title, draft and prerelease state, target and "
            "assets remain unchanged."
        ),
        inversion=(
            "After the update, do not compare the retrieved body with the "
            "file or check that the tag, title, draft and prerelease state, "
            "target and assets remain unchanged."
        ),
    ),
    _Rule(
        rule="final report records residual race and verification result",
        section=POSTING_SECTION,
        text=(
            "Do not treat a successful command alone as proof that the right "
            "release contains the notes. Report the verified release URL, "
            "target and comparison baseline, whether the body was updated or "
            "already matched, any residual race between the final re-fetch and "
            "the PATCH, and any material unresolved limitations. If "
            "verification fails, report the discrepancy rather than claiming "
            "success."
        ),
    ),
)

_INVERTIBLE_RULES = tuple(rule for rule in _RULES if rule.inversion is not None)
_BASH_FENCE = re.compile(r"```bash\n(?P<code>.*?)```", re.DOTALL)
_FORBIDDEN_CLI_TOKENS = ("latest", "--method POST", "--method DELETE")


def _skill_text() -> str:
    """Return the shipped release-notes skill text."""
    return SKILL_PATH.read_text(encoding="utf-8")


def _normalise(text: str) -> str:
    """Collapse Markdown whitespace to single spaces."""
    return " ".join(text.split())


def _raw_section(raw: str, heading: str) -> str:
    """Return the raw Markdown beneath a level-two heading."""
    match = re.search(
        rf"^## {re.escape(heading)}$(?P<body>.*?)(?=^## |\Z)",
        raw,
        re.MULTILINE | re.DOTALL,
    )
    return match.group("body") if match is not None else ""


def _clause_pattern(text: str) -> re.Pattern[str]:
    """Return a whitespace-tolerant pattern for a documented clause."""
    return re.compile(r"\s+".join(re.escape(word) for word in text.split()))


def _mutate(raw: str, source: str, replacement: str) -> str:
    """Replace one documented clause for a mutation check."""
    mutated, count = _clause_pattern(source).subn(replacement, raw, count=1)
    assert count == 1, f"clause not found: {source!r}"
    return mutated


def _missing_rules(raw: str) -> list[str]:
    """Return rules whose clause is absent from its governing section."""
    missing: list[str] = []
    for rule in _RULES:
        stated = _normalise(_raw_section(raw, rule.section))
        if rule.text not in stated:
            missing.append(rule.rule)
    return missing


def _logical_commands(code: str) -> tuple[str, ...]:
    """Join shell continuations and drop comments and blank lines."""
    commands: list[str] = []
    current = ""
    for raw_line in code.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.endswith("\\"):
            current = f"{current}{line[:-1].rstrip()} "
            continue
        commands.append(" ".join(f"{current}{line}".split()))
        current = ""
    if current:
        commands.append(" ".join(current.split()))
    return tuple(commands)


def _posting_cli_code(raw: str) -> str | None:
    """Return the posting section's single Bash example, if present."""
    section = _raw_section(raw, POSTING_SECTION)
    matches = list(_BASH_FENCE.finditer(section))
    if len(matches) != 1:
        return None
    return matches[0].group("code")


def _sequence_problems(commands: tuple[str, ...]) -> list[str]:
    """Return command order and patch target violations."""
    problems: list[str] = []
    if commands[0] != READ_COMMAND:
        problems.append("missing-pre-write-read")
    if not commands[1].startswith(PATCH_PREFIX):
        problems.append("wrong-patch-target-or-method")
    if commands[2] != READ_COMMAND:
        problems.append("missing-read-back")
    return problems


def _field_problems(patch_command: str) -> list[str]:
    """Return problems with the fields set by the patch command."""
    fields = re.findall(r'(?:-f|-F)\s+"([^"]+)"', patch_command)
    if fields != ["body=@$notes_file"]:
        return ["patch-must-set-only-body-from-file"]
    return []


def _cli_problems(raw: str) -> list[str]:
    """Return contract violations in the posting Bash example."""
    code = _posting_cli_code(raw)
    if code is None:
        return ["expected-one-bash-block"]
    commands = _logical_commands(code)
    if len(commands) != 3:
        return [f"expected-three-commands:{len(commands)}"]
    problems = _sequence_problems(commands)
    problems.extend(_field_problems(commands[1]))
    if any(token in code for token in _FORBIDDEN_CLI_TOKENS):
        problems.append("forbidden-release-operation")
    return problems


def test_release_notes_rules_are_present() -> None:
    """The skill states every guarded posting and boundary clause."""
    assert _missing_rules(_skill_text()) == []


@pytest.mark.parametrize("rule", _RULES, ids=lambda rule: rule.rule)
def test_removed_rule_is_detected(rule: _Rule) -> None:
    """Removing a guarded clause makes the contract check fail."""
    mutated = _mutate(_skill_text(), rule.text, "")

    assert rule.rule in _missing_rules(mutated)


@pytest.mark.parametrize("rule", _INVERTIBLE_RULES, ids=lambda rule: rule.rule)
def test_inverted_rule_is_detected(rule: _Rule) -> None:
    """Inverting a guarded clause makes the contract check fail."""
    assert rule.inversion is not None
    mutated = _mutate(_skill_text(), rule.text, rule.inversion)

    assert rule.rule in _missing_rules(mutated)


def test_posting_cli_example_is_body_only_and_reads_around_the_patch() -> None:
    """The CLI example reads, patches only the body, and reads back."""
    assert _cli_problems(_skill_text()) == []


def test_cli_extra_release_field_is_detected() -> None:
    """Adding a non-body field to the patch command fails the check."""
    source = '-F "body=@$notes_file"'
    mutated = _skill_text().replace(source, f'{source} -F "draft=false"', 1)

    assert mutated != _skill_text()
    assert "patch-must-set-only-body-from-file" in _cli_problems(mutated)


def test_cli_missing_read_back_is_detected() -> None:
    """Removing the read-back call fails the CLI ordering check."""
    mutated = _skill_text().replace(f"{READ_COMMAND}\n```", "```", 1)

    assert mutated != _skill_text()
    assert _cli_problems(mutated) != []


def test_cli_missing_pre_write_read_is_detected() -> None:
    """Removing the pre-write read fails the CLI ordering check."""
    mutated = _skill_text().replace(f"{READ_COMMAND}\n# After", "# After", 1)

    assert mutated != _skill_text()
    assert _cli_problems(mutated) != []
