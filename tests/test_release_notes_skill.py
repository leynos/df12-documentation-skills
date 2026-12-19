"""Contract: release-notes guards release boundaries and posting changes.

The ``release-notes`` skill is agent-facing Markdown guidance with no
executable implementation, so its clause checks cover the contract text only
and do not prove that an agent will obey it at runtime. They assert the
explicit posting authorization gate, body-only scope, pre-write re-fetch and
concurrency guard, read-back and reporting requirements, and release-boundary
rules.

The CLI fallback example is also inspected structurally and executed under a
``cmd_mox`` stub for ``gh``: it must read the verified release before writing,
patch only ``body`` from the validated file, and read the release back
afterwards. Parametrized mutation cases remove or invert each guarded clause
so a missing rule fails the suite, and behavioural mutations confirm the CLI
checks fail when a read is missing, a patch field is added, or the read-back
is absent.
"""

from __future__ import annotations

import dataclasses as dc
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

if TYPE_CHECKING:
    from cmd_mox import CmdMox, Invocation

ROOT = Path(__file__).resolve().parents[1]
SKILL_PATH = ROOT / "skills" / "release-notes" / "SKILL.md"
BOUNDARY_SECTION = "1. Establish the release boundary"
POSTING_SECTION = "6. Post to an existing release"
READ_COMMAND = 'gh api "repos/$repo/releases/$release_id"'
PATCH_PREFIX = 'gh api --method PATCH "repos/$repo/releases/$release_id"'
_EXPECTED_READ_ARGS = ("api", "repos/leynos/example/releases/123")
_EXPECTED_PATCH_ARGS = (
    "api",
    "--method",
    "PATCH",
    "repos/leynos/example/releases/123",
)
_FIELD_OPTIONS = frozenset({"-f", "-F", "--field", "--raw-field"})
_LONG_FIELD_PREFIXES = ("--field=", "--raw-field=")
pytest_plugins = ("cmd_mox.pytest_plugin",)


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


@dc.dataclass(frozen=True)
class _CliMutation:
    """Describe one behavioural CLI mutation and its expected violation."""

    name: str
    kind: str
    calls: int
    expected: str


_CLI_MUTATIONS: tuple[_CliMutation, ...] = (
    _CliMutation(
        name="missing-pre-write-read",
        kind="missing-pre-write-read",
        calls=2,
        expected="missing-pre-write-read",
    ),
    _CliMutation(
        name="missing-read-back",
        kind="missing-read-back",
        calls=2,
        expected="missing-read-back",
    ),
    _CliMutation(
        name="extra-patch-field",
        kind="extra-patch-field",
        calls=3,
        expected="patch-must-set-only-body-from-file",
    ),
)
_PATCH_COMMAND = f'{PATCH_PREFIX} -F "body=@$notes_file"'
_SEQUENCE_CHOICES = (
    ("read", READ_COMMAND),
    ("patch", _PATCH_COMMAND),
    ("other-read", 'gh api "repos/$repo/tags"'),
    ("other-patch", 'gh api --method PATCH "repos/$repo/tags"'),
    ("post", 'gh api --method POST "repos/$repo/releases/$release_id"'),
)
_FIELD_FORMS = (
    ("separate", "-f"),
    ("separate", "-F"),
    ("separate", "--field"),
    ("separate", "--raw-field"),
    ("equals", "--field="),
    ("equals", "--raw-field="),
    ("attached", "-f"),
    ("attached", "-F"),
)
_FIELD_VALUES = (
    "body=@$notes_file",
    "draft=false",
    "name=Other",
    "custom=value with space",
)
_QUOTING_STYLES = ("bare", "single", "double")


@dc.dataclass(frozen=True)
class _FieldItem:
    """Describe one gh api field option for property generation."""

    form: tuple[str, str]
    value: str
    quoting: str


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


def _field_values(tokens: list[str]) -> list[str]:
    """Return the field option values from parsed gh api arguments."""
    values: list[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token in _FIELD_OPTIONS:
            if index + 1 < len(tokens):
                values.append(tokens[index + 1])
            else:
                values.append("")
            index += 2
            continue
        if token.startswith(_LONG_FIELD_PREFIXES):
            values.append(token.split("=", 1)[1])
        elif len(token) > 2 and token[:2] in {"-f", "-F"}:
            values.append(token[2:])
        index += 1
    return values


def _field_problems(patch_command: str) -> list[str]:
    """Return problems with the fields set by the patch command."""
    try:
        tokens = shlex.split(patch_command)
    except ValueError:
        return ["patch-command-unparseable"]
    if _field_values(tokens) != ["body=@$notes_file"]:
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


def _run_posting_cli(
    tmp_path: Path, code: str, notes_file: Path
) -> subprocess.CompletedProcess[str]:
    """Execute the posting CLI block with release variables set."""
    shell = shutil.which("sh")
    assert shell is not None, "a POSIX shell is required to run the posting CLI"
    env = os.environ.copy()
    env.update({
        "repo": "leynos/example",
        "release_id": "123",
        "notes_file": str(notes_file),
    })
    return subprocess.run(
        [shell, "-ec", code],
        capture_output=True,
        check=False,
        cwd=tmp_path,
        env=env,
        stdin=subprocess.DEVNULL,
        text=True,
    )


def _is_expected_patch(command: tuple[str, ...], notes_file: Path) -> bool:
    """Return whether a gh invocation is the expected body-only patch."""
    return command[:4] == _EXPECTED_PATCH_ARGS and command[4:] == (
        "-F",
        f"body=@{notes_file}",
    )


def _first_read_problems(commands: list[tuple[str, ...]]) -> list[str]:
    """Return a problem when the first call is not the release read."""
    if commands and commands[0] == _EXPECTED_READ_ARGS:
        return []
    return ["missing-pre-write-read"]


def _patch_problems(commands: list[tuple[str, ...]], notes_file: Path) -> list[str]:
    """Return target or field problems for the patch call."""
    if len(commands) < 2 or commands[1][:4] != _EXPECTED_PATCH_ARGS:
        return ["wrong-patch-target-or-method"]
    if not _is_expected_patch(commands[1], notes_file):
        return ["patch-must-set-only-body-from-file"]
    return []


def _read_back_problems(commands: list[tuple[str, ...]]) -> list[str]:
    """Return a problem when the final call is not the release read."""
    if len(commands) >= 3 and commands[2] == _EXPECTED_READ_ARGS:
        return []
    return ["missing-read-back"]


def _invocation_problems(invocations: list[Invocation], notes_file: Path) -> list[str]:
    """Return ordering, targeting, field, or read-back violations."""
    commands = [tuple(invocation.args) for invocation in invocations]
    return (
        _first_read_problems(commands)
        + _patch_problems(commands, notes_file)
        + _read_back_problems(commands)
    )


def _empty_gh_response(_invocation: Invocation) -> tuple[str, str, int]:
    """Return an empty successful response from the stubbed gh CLI."""
    return "{}", "", 0


def _posting_cli_mutation(raw: str, source: str, replacement: str) -> str:
    """Replace part of a CLI block and confirm the mutation matched."""
    mutated = raw.replace(source, replacement, 1)
    assert mutated != raw, f"CLI mutation did not match: {source!r}"
    return mutated


def _reorder_patch_before_read(raw: str) -> str:
    """Move the PATCH before the first read while keeping three commands."""
    first_read = f"{READ_COMMAND}\n"
    comment = "# After the identity, evidence, and concurrency checks above:\n"
    patch = f'{PATCH_PREFIX} \\\n  -F "body=@$notes_file"\n'
    original = f"{first_read}{comment}{patch}{first_read}"
    reordered = f"{comment}{patch}{first_read}{first_read}"
    return _posting_cli_mutation(raw, original, reordered)


def _quote_word(word: str, quoting: str) -> str:
    """Render one shell word with the requested quoting style."""
    if quoting == "single":
        return f"'{word}'"
    if quoting == "double":
        return f'"{word}"'
    if any(character.isspace() for character in word):
        return shlex.quote(word)
    return word


def _render_field_option(form: tuple[str, str], value: str, quoting: str) -> str:
    """Render one gh api field option in its requested spelling."""
    mode, option = form
    if mode == "separate":
        return f"{_quote_word(option, quoting)} {_quote_word(value, quoting)}"
    return _quote_word(f"{option}{value}", quoting)


def _mutated_cli_code(code: str, kind: str) -> str:
    """Return the requested behavioural mutation of the CLI block."""
    if kind == "missing-pre-write-read":
        return _posting_cli_mutation(code, f"{READ_COMMAND}\n", "")
    if kind == "missing-read-back":
        before, separator, after = code.rpartition(f"{READ_COMMAND}\n")
        assert separator, "documented CLI block must contain the read-back call"
        return before + after
    return _posting_cli_mutation(
        code,
        '-F "body=@$notes_file"',
        '-F "body=@$notes_file" -F draft=false',
    )


def _execute_posting_cli(
    tmp_path: Path, code: str, cmd_mox: CmdMox, calls: int
) -> tuple[list[Invocation], Path]:
    """Run the posting CLI block against a counted gh stub."""
    gh = cmd_mox.mock("gh").runs(_empty_gh_response)
    gh.times(calls)
    cmd_mox.replay()
    notes_file = tmp_path / "notes.md"
    notes_file.write_text("# Release notes\n", encoding="utf-8")
    result = _run_posting_cli(tmp_path, code, notes_file)
    cmd_mox.verify()
    assert result.returncode == 0, "posting CLI block must exit successfully"
    return gh.invocations, notes_file


def test_release_notes_rules_are_present() -> None:
    """The skill states every guarded posting and boundary clause."""
    missing = _missing_rules(_skill_text())
    assert missing == [], f"missing release-notes clauses: {missing}"


@pytest.mark.parametrize("rule", _RULES, ids=lambda rule: rule.rule)
def test_removed_rule_is_detected(rule: _Rule) -> None:
    """Removing a guarded clause makes the contract check fail."""
    mutated = _mutate(_skill_text(), rule.text, "")

    assert rule.rule in _missing_rules(mutated), (
        f"removed clause was not detected: {rule.rule}"
    )


@pytest.mark.parametrize("rule", _INVERTIBLE_RULES, ids=lambda rule: rule.rule)
def test_inverted_rule_is_detected(rule: _Rule) -> None:
    """Inverting a guarded clause makes the contract check fail."""
    assert rule.inversion is not None, f"missing inversion for {rule.rule}"
    mutated = _mutate(_skill_text(), rule.text, rule.inversion)

    assert rule.rule in _missing_rules(mutated), (
        f"inverted clause was not detected: {rule.rule}"
    )


def test_documented_cli_example_is_body_only_and_reads_around_the_patch() -> None:
    """The CLI example reads, patches only the body, and reads back."""
    problems = _cli_problems(_skill_text())
    assert problems == [], f"documented CLI example violations: {problems}"


@pytest.mark.parametrize(
    "extra",
    [
        '-F "draft=false"',
        "-f draft=false",
        "-F draft=false",
        "--field draft=false",
        "--raw-field draft=false",
        "--field=draft=false",
    ],
    ids=[
        "short-F-quoted",
        "short-f-unquoted",
        "short-F-unquoted",
        "long-field",
        "long-raw-field",
        "long-field-equals",
    ],
)
def test_cli_extra_release_field_is_detected(extra: str) -> None:
    """Adding any extra field option to the patch command fails the check."""
    raw = _skill_text()
    source = '-F "body=@$notes_file"'
    mutated = raw.replace(source, f"{source} {extra}", 1)
    assert mutated != raw, f"mutation did not change skill text: {extra!r}"
    problems = _cli_problems(mutated)
    assert "patch-must-set-only-body-from-file" in problems, (
        f"extra field {extra!r} was not detected: {problems}"
    )


def test_cli_replaced_pre_write_read_is_detected() -> None:
    """Replacing the pre-write read keeps three commands and is detected."""
    mutated = _posting_cli_mutation(
        _skill_text(),
        f"{READ_COMMAND}\n# After",
        'gh api "repos/$repo/tags"\n# After',
    )
    problems = _cli_problems(mutated)
    assert "missing-pre-write-read" in problems, (
        f"replaced pre-write read was not detected: {problems}"
    )


def test_cli_reordered_patch_before_read_is_detected() -> None:
    """Moving the PATCH before the first read keeps three commands."""
    mutated = _reorder_patch_before_read(_skill_text())
    problems = _cli_problems(mutated)
    assert "missing-pre-write-read" in problems, (
        f"reordered pre-write read was not detected: {problems}"
    )
    assert "wrong-patch-target-or-method" in problems, (
        f"reordered patch target was not detected: {problems}"
    )


@pytest.mark.parametrize(
    ("source", "replacement"),
    [
        (f"{READ_COMMAND}\n```", "```"),
        (f"{READ_COMMAND}\n# After", "# After"),
    ],
    ids=["missing-read-back", "missing-pre-write-read"],
)
def test_cli_deleted_command_hits_count_guard(source: str, replacement: str) -> None:
    """Removing a read call with the block hits the command-count guard."""
    mutated = _posting_cli_mutation(_skill_text(), source, replacement)
    problems = _cli_problems(mutated)
    assert problems == ["expected-three-commands:2"], (
        f"deleted read must hit the count guard: {problems}"
    )


@pytest.mark.cmd_mox(auto_lifecycle=False)
def test_posting_cli_example_executes_read_patch_read(
    tmp_path: Path, cmd_mox: CmdMox
) -> None:
    """Execute the documented CLI block and verify read, body PATCH, read-back."""
    code = _posting_cli_code(_skill_text())
    assert code is not None, "posting section must contain one Bash block"
    invocations, notes_file = _execute_posting_cli(tmp_path, code, cmd_mox, 3)
    problems = _invocation_problems(invocations, notes_file)
    assert problems == [], f"posting CLI contract violations: {problems}"


@pytest.mark.cmd_mox(auto_lifecycle=False)
@pytest.mark.parametrize("mutation", _CLI_MUTATIONS, ids=lambda mutation: mutation.name)
def test_posting_cli_mutation_is_detected(
    tmp_path: Path, cmd_mox: CmdMox, mutation: _CliMutation
) -> None:
    """Executing each mutated CLI block reports its expected violation."""
    code = _posting_cli_code(_skill_text())
    assert code is not None, "posting section must contain one Bash block"
    mutated = _mutated_cli_code(code, mutation.kind)
    invocations, notes_file = _execute_posting_cli(
        tmp_path, mutated, cmd_mox, mutation.calls
    )
    problems = _invocation_problems(invocations, notes_file)
    assert mutation.expected in problems, (
        f"{mutation.name} was not detected: {problems}"
    )


@given(
    items=st.lists(
        st.builds(
            _FieldItem,
            form=st.sampled_from(_FIELD_FORMS),
            value=st.sampled_from(_FIELD_VALUES),
            quoting=st.sampled_from(_QUOTING_STYLES),
        ),
        max_size=4,
    )
)
@settings(max_examples=100, deadline=None)
@example(items=[_FieldItem(("separate", "-F"), "body=@$notes_file", "double")])
@example(items=[])
def test_field_problems_accept_only_the_body_field(items: list[_FieldItem]) -> None:
    """The field parser accepts exactly one body field and rejects anything else."""
    options = [
        _render_field_option(item.form, item.value, item.quoting) for item in items
    ]
    command = " ".join([
        "gh",
        "api",
        "--method",
        "PATCH",
        "repos/$repo/releases/$release_id",
        *options,
    ])
    accepted = [item.value for item in items] == ["body=@$notes_file"]
    expected = [] if accepted else ["patch-must-set-only-body-from-file"]
    problems = _field_problems(command)
    assert problems == expected, f"field parser mismatch for {command!r}: {problems}"


@given(sequence=st.lists(st.sampled_from(_SEQUENCE_CHOICES), min_size=3, max_size=3))
@settings(max_examples=100, deadline=None)
def test_sequence_problems_accept_only_read_patch_read(
    sequence: list[tuple[str, str]],
) -> None:
    """The sequence checker accepts only read, release PATCH, read."""
    names = [name for name, _ in sequence]
    commands = tuple(command for _, command in sequence)
    problems = _sequence_problems(commands)
    assert (problems == []) == (names == ["read", "patch", "read"]), (
        f"sequence checker mismatch for {names!r}: {problems}"
    )
