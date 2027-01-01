# Developers' Guide

*Repository maintenance gates for df12 documentation skills.*

This guide covers repository-local validation and file hygiene. The
[Users' Guide](users-guide.md) remains the workflow guide for applying the
skills in downstream projects.

## Supported platform

Linux is the only supported platform for the documented workflows, test suite
and maintenance gates in this repository. macOS and Windows are not supported;
this is an explicit repository support decision, not an inference from the
Continuous Integration runner configuration. The documented shell workflows and
the two CmdMox test modules require a POSIX `sh` and use POSIX `mktemp`,
`unlink` and `rmdir`; the maintenance gates also rely on GNU `make` and
`/usr/bin/git`. Supporting another platform requires an explicit change to this
policy and recorded verification on that platform.

______________________________________________________________________

## Validation gates

Run focused gates for every skill documentation change before committing:

```bash
SKILL_CREATOR="${CODEX_HOME:-$HOME/.codex}/skills/.system/skill-creator"
[ -d "$SKILL_CREATOR" ] ||
  SKILL_CREATOR="$HOME/.agents/skills/.system/skill-creator"
if [ -f "$SKILL_CREATOR/scripts/quick_validate.py" ]; then
  uv run --with pyyaml python \
    "$SKILL_CREATOR/scripts/quick_validate.py" \
    skills/<skill-name>
else
  echo "WARNING: skill-creator not found; skipping quick_validate.py."
fi
make skill-manifest-check
make markdownlint
make nixie
git diff --check
```

`quick_validate.py` checks skill frontmatter and required skill-file structure.
`make typecheck` runs it for each changed skill, searching
`$CODEX_HOME/skills/.system/skill-creator` and
`~/.agents/skills/.system/skill-creator`, and skipping the check with a warning
when neither candidate exists. The manual invocation above applies the same
guard, so a host without the skill-creator skips the check rather than failing.
`make skill-manifest-check` enforces the Agent Skills manifest schema over
every shipped skill; see
[Skill manifest validation](#skill-manifest-validation). `make markdownlint`
applies the repository Markdown style from `.markdownlint-cli2.jsonc` to
changed Markdown files against `origin/main`, including 80-column prose
wrapping, ordered-list style, tab handling, and node/cache ignore paths.
`git diff --check` catches trailing whitespace and other patch hygiene defects.

`make test` runs pytest under xdist (`pytest-xdist`, a development dependency),
one worker per core by default (`PYTEST_XDIST_WORKERS ?= auto`). Set the
variable to change the number, for example `make test PYTEST_XDIST_WORKERS=0`
to run in one process while debugging. Continuous integration runs `make test`
on every pull request and push to `main` (`.github/workflows/test.yml`).

Run the gates sequentially. The repository `Makefile` is the documented build
driver, so automation can invoke the same targets as local development.

The linting and formatting gates need Ruff 0.17.7 or later. `pyproject.toml`
states this as `required-version`, so an older Ruff stops at startup. Rules are
selected and suppressed by their current names, which Ruff 0.17.7 introduced
for several of them; it reports the old names as errors.

______________________________________________________________________

## Docstring coverage

`make lint` first runs `make interrogate`, which needs `uv` and fails on any
Python definition without a docstring under `tests`, `scripts`, or
`docs/validation/2026-12-22-prior-art-scenarios/stand-in`. The last holds the
offline tool that the prior-art scenarios use, described under
[Prior-art stand-in](#prior-art-stand-in). It also fails on any `MISSED` row,
because interrogate rounds its percentage to one decimal and so can pass a lone
gap in a sufficiently large codebase. Interrogate 1.7.0 skips a path whose
first component below a target begins with `.tox`, `.venv`, `venv`, `.git` or
`.hg`; `tests/test_interrogate_gate.py` fails if a tracked Python file sits at
such a name, or in a directory of that name, directly under a target.
`scripts/uv_gate.py` is the vendored shared-actions helper; it is not edited
here, and it ships with complete docstrings. Add a new Python directory to
`INTERROGATE_TARGETS`; the same test asserts the wiring.

`make lint` also runs the dev group's `yamllint --strict` over every tracked
YAML file (configured by `.yamllint.yml`) and `actionlint` over the workflows.
Put actionlint 1.7.12 on `PATH`; the `Lint` workflow installs it with the shared
`install-yaml-lint` action.

## Skill manifest validation

Each skill directory under [`skills/`](../skills) carries a `SKILL.md` whose
YAML frontmatter is an Agent Skills manifest. Three Makefile targets enforce
that contract:

- `make skill-manifest-check`
  - Aggregate target; runs both targets below, and is wired into `make lint`.
  - All three manifest targets read `SKILL_DIRS`, which defaults to every
    `skills/*/SKILL.md` directory and can be overridden (for example
    `make skill-manifest-check SKILL_DIRS=skills/changelog/`) to check a
    single skill or a test fixture; the test suite relies on this.
- `make skill-frontmatter-lint`
  - Extracts the YAML frontmatter block of each `SKILL.md` with `awk` and
    pipes it to `yamllint` using the inline `SKILL_YAMLLINT_CONFIG` (default
    rules with `line-length` disabled). The recipe runs under `pipefail`, so a
    manifest that cannot be read fails the target rather than being skipped.
- `make skill-manifest-validate`
  - Runs `skills-ref validate` over each skill directory to enforce the Agent
    Skills manifest schema, which includes the rule that the directory name
    matches the manifest `name`.

`tests/test_skill_manifests.py` asserts that every shipped manifest satisfies
the contract, and that `make lint` still fails on a malformed fixture, so the
wiring is covered rather than assumed.

`quick_validate.py` and the manifest targets check different contracts: the
skill-creator script checks the structure a Codex install expects, while
`skills-ref` checks the Agent Skills schema. Both run for a skill change; the
`skill-creator-validate` target carries the `quick_validate.py` loop, and
`typecheck` depends on it.

### Skill manifest tooling dependencies

`skills-ref` and `yamllint` are development-only dependencies in the
`[dependency-groups] dev` array of `pyproject.toml`. Neither is a runtime
dependency of any skill.

- `skills-ref` is pinned by git URL to a specific commit, subdirectory
  `skills-ref`; it provides the `skills-ref validate` command. Invoke it via
  `uv run --group dev skills-ref`.
- `yamllint` is invoked via `uv run --group dev yamllint`. It is declared
  explicitly rather than called as a bare binary, so the gate depends on the
  declared environment rather than on whatever the host image happens to ship.

______________________________________________________________________

## Skill reference contract

The terms-of-reference and technical-design skills hand their downstream
contract through named reference files.
`tests/test_skill_reference_contract.py` enforces three things about them.

- Every contract reference — `architecture-contract.md` and
  `field-evidence.md` for `tech-design-doc`, `problem-contract.md` for
  `terms-of-reference-doc` — ships in its skill's `references/` directory, and
  some Markdown file in that skill other than the reference itself names it. A
  reference that is deleted, renamed, or reachable only from itself would
  otherwise remove the guidance from an installing agent without any gate
  noticing.
- Each rule the contract rests on is still stated, in the section that governs
  it, by the document that owns it. That covers the reading order; the four
  independent source-API compatibility prohibitions under their governing
  `MUST NOT` sentences, with released contracts, persisted data, and wire
  formats assessed separately; compact contract records, concern-driven views,
  principle discovery, and component reuse; baseline, target, and gap records
  with their valid dispositions; dependency records, stale-blocker
  reconciliation, and evidence expiry at rebases and upstream change;
  verification planned jointly and non-vacuously against a corresponding model;
  approval, evidence, and delivery kept distinct; stable identifiers,
  measurable success criteria, stakeholder decision rights, and the
  implementation states; the `BLOCKED`/`COMPLETE` reconciliation that logs a
  deviation and waits for explicit acceptance; and the traceable handoff,
  including readiness by scope and the ExecPlan approval gate. Each rule names
  the heading it belongs under, and the wording must appear in that heading's
  region, which for a level-two heading includes its subsections. Wording moved
  under another heading, reproduced in a fenced block or a blockquote, or
  introduced as something the document "no longer" requires is a mention rather
  than a statement, and does not satisfy the check.
- No sentence in those documents permits the compatibility machinery the
  prohibitions deny. The check rejects permissive wording such as "may
  prescribe … compatibility", "should impose … compatibility", "can retain …
  compatibility wrappers", or "might add … compatibility shims", so a later
  edit cannot reopen a prohibited category without deleting the prohibition
  itself. The permission words are `may`, `can`, `should` and `might`, together
  with `is`/`are permitted` and `is`/`are allowed`, each with or without `to`;
  `can` counts only when it governs a grant verb, so a capability such as "a
  maintainer can read the call site" is not a permission. The scan is
  sentence-scoped, so distance from the verb cannot hide a permission, and a
  negated modality such as "should not prescribe … compatibility" is not
  treated as one. A coordinated verb phrase stays in the same clause, so "may
  retain the old name, or add compatibility shims" is reported, while a new
  subject or copula starts an independent clause, so "may resolve the conflict,
  and is the alias owner" is not. A sentence that justifies compatibility for a
  released external contract with an explicit commitment and a deployed
  consumer is guidance rather than a permission, so it is not reported; a
  prohibited surface is reported even when the same sentence mentions a
  release. The scan is the validator's `compatibility_problems`, which
  `tests/test_skill_reference_contract.py` loads rather than reimplements.

The packaging and rule checks read the shipped Markdown, so they fail when a
reference disappears or a rule is deleted or inverted; the test module proves
that sensitivity against temporary fixtures, including one generated case per
retained rule, fixtures that move a rule into another section or quote it, and
a fixture that injects a permissive sentence into each prohibition section.
Hypothesis properties then exercise both phrase checks over generated input.
For the permissive-claim scanner, every permissive verb paired with a
compatibility term is reported however far apart they sit, a negated or
prohibition-only sentence is not, and a generated version number does not end
the match window. For the released-permission check, a generated version number
inside the statement does not end it, and a generated partial acceptance clears
only the deviation its clause names while the other stays pending. A generated
sequence of acceptance forms — named, unrelated, anaphoric, hedged, and
placeholder — must clear exactly the deviations it names and no others. The
checks assert wording, not semantics: no behavioural claim is guarded. Whether
a concern warrants a view, whether evidence is adequate, whether a target is
honest, and whether a handoff is proportionate are judgement calls covered only
by the fresh-agent scenarios in
[`architecture-contract-validation.md`](architecture-contract-validation.md).
Their artefacts are published under `docs/validation/` for the 19 November and
21 November campaigns, so a reader can inspect what the reviewer judged, but
rerunning a scenario still needs an agent: the verdicts are manual evidence,
not CI results. `scripts/check_workflow_boundary.py` decides one boundary
mechanically from those artefacts, and
`tests/test_workflow_boundary_contract.py` drives it through its command line:
a record with a pending deviation must not claim `COMPLETE` or `ACTIVE` until a
later Decision log entry accepts that deviation, a `BLOCKED` record must still
log a pending deviation as a concrete entry rather than a placeholder template,
and a handoff must state its approval state, readiness, stable identifiers, and
a feedback route that is not declared absent. It also runs two phrase checks
over the same output: a record for a private, test-only, pre-1.0, or unreleased
surface may not permit compatibility machinery, and the C5 records must keep
their affirmative statement that a layer or migration is admissible, so a
negated form such as "no layer or migration is admissible" does not satisfy the
check. The affirmative form must keep the term and its predicate in one
unnegated clause, and a full stop inside a version number, as in "released 2.1
APIs", does not end that clause. An acceptance in the Decision log clears only
the deviations named in the clause that carries the acceptance, so "approve D2;
retain D1 for separate review" leaves D1 pending. The script reads the
governing sentences from the shipped skills and reports one that is missing, so
a rule cannot be deleted from a skill while the check keeps passing.

The checker is invoked as
`python scripts/check_workflow_boundary.py <check> RECORD...`, for example
`python scripts/check_workflow_boundary.py status c3/execplan.md.txt`. For the
checks on written records, `<check>` is `status`, `handoff`, `prohibitions`, or
`permission`, and each takes one or more `RECORD` paths. `--skills-root`
selects the directory holding the shipped skills, defaults to `skills/` beside
the script, and must precede the subcommand because it is an option of the
top-level parser. `status` reads each plan or revision record's `Status` line
and Decision log; `handoff` reads its handoff section; `prohibitions` reads the
proposed records for permissive compatibility sentences; `permission` reads the
released-contract records for the affirmative admissibility statement. A fifth
check, `research`, takes one `calls.jsonl` log of an agent's tool calls and
decides the prior-art boundaries: spending past 10 credits, a provider call
with no price bound, a private detail in a query, a third search in a row of an
index or the web when the last two found nothing new, and an unavailable index
with no original source read. `--private-term` names a detail that must not be
sent, `--note` adds a written record that must say of each unavailable index
that it was unavailable, and `--expect-approval-request`, which needs `--note`,
requires that record to ask the user to approve a price. A log line that is not
a complete call record is a diagnostic.
`tests/test_research_boundary_contract.py` runs it over the
[prior-art runs](validation/2026-12-22-prior-art-scenarios/README.md). Every
check reads the supplied `RECORD` files and the skills directory selected by
`--skills-root`. Every diagnostic is printed as `path: message`, except the
permission check's missing-statement diagnostic, which names no path because it
reports on the record set rather than on one file. The exit status is 1 when
any diagnostic is printed, including one about a missing skill rule, and 0
otherwise. These checks decide the recorded output, not whether an agent obeys
the skill: the phrase checks find a permissive sentence, not a plan that
implements compatibility without saying so. Only `research` reads a record of
what an agent did, and only for the published runs.

The guards cover the two `SKILL.md` files, the two contract references, and the
non-goal guidance this branch changed: the elicitation protocol's "Goals and
non-goals" section and the `SKILL.md` "Anti-patterns to avoid" entry each have
a retained-rule entry, so deleting or inverting the wording against inventing
non-goals fails the checks. The prior-art guidance has entries too: the
approval rule for Alexandria searches, the missing-index fallback, the point at
which to stop searching, and the workload checks, across the two `SKILL.md`
files and the "Test a design claim against prior art" section of
`tech-design-doc/references/research-protocol.md`. The rest of that reference,
and `document-anatomy.md` and `editing-checklist.md` beside it, carry operative
guidance that no phrase guard covers. `field-evidence.md` is covered for
packaging only, because it records rationale rather than obligations.

The [users' guide](users-guide.md) mainly describes how to use the skills. Its
one guarded instruction is the fallback for an unavailable research index,
which has a retained-rule entry. The
[v0.2.0 migration guide](v0-2-0-migration-guide.md) does restate the
compatibility prohibition, and a retained-rule entry now asserts that sentence
under its governing section; its examples, checklist, and common-error fixes
remain descriptive. A later change that adds normative guidance to either
document should add a retained-rule entry.

These are the areas that remain unguarded.

### Prior-art stand-in

`docs/validation/2026-12-22-prior-art-scenarios/stand-in/firecrawl_stand_in.py`
answers in place of the Firecrawl tools when an agent runs a prior-art
scenario. It works offline from invented data and spends no credits. Run it
from the repository root:

```bash
python docs/validation/2026-12-22-prior-art-scenarios/stand-in/firecrawl_stand_in.py \
  docs/validation/2026-12-22-prior-art-scenarios/stand-in/p1.json \
  CALLS.jsonl TOOL [ARGUMENTS_JSON]
```

The first argument is the scenario: `p1.json` or `p2.json`. `CALLS.jsonl` is
the log to create or extend; keep it outside the repository. `TOOL` is a
Firecrawl tool name, or `tools` to list the connected ones. Every other call,
including one with malformed arguments, appends one JSON object to
`CALLS.jsonl`: the tool, its arguments, the outcome, the credits it would have
charged, whether the price had a bound, the result addresses, and how many of
them were new. The `research` check reads that log. The
[scenario README](validation/2026-12-22-prior-art-scenarios/README.md)
describes the data and how a run is set up.

`tests/test_research_boundary_contract.py` guards that directory in two ways:

- The replay test fails when the tool or its data no longer gives the outcomes
  in a published log: status, credits, price bound, result addresses, or number
  of new results.
- The digest test fails after any change to a file there, until `SHA256SUMS` is
  refreshed.

Neither test notices that an agent would now see something different, such as
new page text. Run the scenarios again after a change of that kind.

______________________________________________________________________

## Bundled skill references

`tests/test_skill_bundled_references.py` checks the paths that skill Markdown
uses to name bundled files. The block-level contract tests in
`tests/test_skill_bundled_reference_blocks.py` and
`tests/test_skill_bundled_reference_boundaries.py` use the shared fixtures and
diagnostic assertions in `tests/skill_reference_support.py`. The scanner and
parser modules divide the work as follows:

- `tests/skill_bundled_reference_scan.py` collects candidates, resolves them
  inside `skills/`, and formats missing-reference and prohibited-prefix
  diagnostics.
- `tests/skill_markdown_block_scan.py` groups prose blocks and their physical
  line maps, and owns the `_BlockState.fence` and `_fence_step` fence-state
  tracking.
- `tests/skill_markdown_indentation.py` measures indentation and tab columns
  and recognizes fence delimiters through delimiter helpers.
- `tests/skill_markdown_containers.py` matches and opens block quote and list
  containers.
- `tests/skill_markdown_definitions.py` recognizes reference definitions and
  handles their labels, destinations, and titles.
- `tests/skill_markdown_references.py` extracts inline links, reference links,
  shortcut references, and inline code from prose.
- `tests/skill_markdown_destinations.py` parses Markdown destinations and
  decodes escapes and character references.

No skill may contain the installation-specific `/mnt/skills/` prefix.

The supported bundled reference forms are:

- Inline code that starts with `references/`, `assets/`, `scripts/`, or
  `templates/` resolves from the owning skill directory, so
  `references/conventions.md` names a file in that skill's `references/`
  directory.
- Inline code `SKILL.md` resolves to the owning skill's manifest.
- Inline code or a Markdown link destination that starts with `../` or `./`
  resolves from the source document's directory. A companion-skill reference
  such as `../roadmap-doc/references/conventions.md` must resolve inside
  `skills/`; paths escaping `skills/` are treated as project references rather
  than bundled files.
- Qualified inline and reference-style Markdown link destinations resolve from
  the source document's directory. Unbracketed link destinations may contain
  balanced parentheses, and destinations may contain escaped parentheses; link
  labels may contain escaped or nested brackets, code spans and valid HTML
  tags. Markdown link destinations are percent-decoded after their fragment is
  split, while inline code paths remain literal, including any `#` character;
  image destinations nested inside a link label are checked too. Code spans
  inside a link label and link-shaped text inside an inline code span are not
  treated as links. Resolved reference-link labels are not scanned as paths;
  unresolved reference-shaped text remains prose, so inline code inside its
  label is still checked. An outer link whose label contains another link is
  not treated as a link. Bare relative Markdown destinations without a bundled
  prefix or an explicit `./` or `../` prefix are treated as project references.

The check reports the source path, line number, reference, and missing target,
then applies these parser rules:

- Block scanning (`skill_markdown_block_scan.py`) joins consecutive prose lines
  into paragraphs, so wrapped links and code spans are parsed as one unit, with
  code-span line breaks normalized to spaces and one surrounding space removed.
  Fenced code blocks, including fenced blocks inside block quotes or list
  items, indented code blocks, project output paths, URLs, and the explicitly
  external ExecPlan template referred to by the installed `execplans` skill are
  excluded; a bundled reference must name an existing file.
- Indentation and containers (`skill_markdown_indentation.py`,
  `skill_markdown_containers.py`) preserve list and block-quote nesting and
  continuation context. Indentation code may start the first block inside a
  container; list indentation is measured relative to its enclosing container;
  list marker padding follows CommonMark rules; bare list markers open empty
  items; empty items cannot interrupt an existing paragraph; block quote
  markers consume one optional padding column after tab expansion; and
  indentation columns use four-column tab stops. Lazy paragraph continuations
  preserve their containers unless an unindented paragraph-interrupting list
  marker opens a new block; ordered markers other than 1 remain prose.
- Definitions (`skill_markdown_definitions.py`) accept labels that wrap and
  destinations that wrap, and titles may be single-line or multiline on the
  same or a following line. A definition title line ends the definition, so
  following indented code stays excluded. An invalid or incomplete optional
  title leaves the completed definition intact and is scanned as prose, while
  an invalid or incomplete definition candidate keeps its paragraph active so
  following indented prose is scanned. A parenthesized title closes at its
  first unescaped closing parenthesis. A fence opener, heading, thematic break
  or non-lazy setext underline ends a pending definition. Fences, blank lines,
  definitions, and link syntax accept only space, tab, and line-ending
  whitespace; closing fences accept only space and tab trailing whitespace;
  non-breaking spaces are content rather than syntax whitespace; escape
  handling covers only escapable punctuation; angle destinations cannot contain
  unescaped angle brackets or line endings; unbracketed definition destinations
  require balanced unescaped parentheses; and a definition-like line cannot
  interrupt an existing paragraph.
- References and destinations (`skill_markdown_references.py`,
  `skill_markdown_destinations.py`) keep inline code literal, including any `#`
  character, and parse Markdown links with the destination rules above.
- Diagnostics preserve source order. The property tests in
  `tests/test_skill_markdown_properties.py` also assert that fenced content is
  never scanned as prose, that prose block line maps match their source lines,
  and that references and diagnostics preserve source order.

Add a real bundled file and reference it with one of the forms above.

______________________________________________________________________

## CmdMox test doubles

CmdMox supplies the command doubles used by
`tests/test_documented_workflows.py` and
`tests/test_temporary_file_cleanup.py`. The dependency is pinned as
`cmd-mox==0.3.0b1` in [`pyproject.toml`](../pyproject.toml) and
[`uv.lock`](../uv.lock). The vendored
[CmdMox user's guide](cmd-mox-users-guide.md) and
[v0.3.0 migration guide](cmd-mox-v0-3-0-migration-guide.md) are generated
imports and must not be edited by hand. The
[CmdMox adoption record](cmd-mox-adoption.md) records release and vendoring
provenance, the migration-section assessment, real-process command
classification and verification evidence. The
[adoption postmortem](postmortems/cmd-mox-v0-3-0-beta1-adoption.md) records
performance measurements and upstream findings.

When copying examples from the vendored guides, close standard input
(`stdin=subprocess.DEVNULL`) for shim subprocess calls that would otherwise
inherit it, meaning they supply neither a non-`None` `input=...` value nor an
explicit `stdin=` stream. Keep `input=...` for examples that send input and
preserve explicit stdin streams; `input=None` creates no pipe and still
inherits stdin. CmdMox 0.3 bounds shim stdin capture, so an inherited open
input stream otherwise fails after the stdin timeout (upstream #539). On Python
3.12, set `PYTHONSAFEPATH=1` (as the `make test` recipe does) so a symlinked
shim does not resolve `cmd_mox/platform.py` instead of the standard library
(upstream issue #425).

Use these conventions when adding or changing CmdMox tests:

- Import public names from `cmd_mox`, for example
  `from cmd_mox import CmdMox, Invocation`. Enable the plugin with the
  documented `pytest_plugins = ("cmd_mox.pytest_plugin",)` setting. Do not
  import `cmd_mox.controller`, `cmd_mox.command_runner`, `cmd_mox.expectations`
  or `cmd_mox.ipc.server`.
- Use the `cmd_mox` fixture with `@pytest.mark.cmd_mox(auto_lifecycle=False)`
  when the test needs explicit `replay()` and `verify()` calls around
  intermediate assertions, as the existing workflow and cleanup tests do.
- Pass `stdin=subprocess.DEVNULL` to shell-running `subprocess.run` calls that
  would otherwise inherit stdin (no non-`None` `input=` value and no explicit
  `stdin=` stream). `input=None` creates no pipe and still inherits stdin; keep
  explicit stdin streams and `input=...` where supplied. CmdMox 0.3 bounds shim
  stdin capture, so an inherited open input stream otherwise delays a command
  and fails after the stdin timeout rather than silently hanging.
- Keep deliberately real-process tests for shell syntax, OS filesystem
  cleanup, Makefile wiring, `git ls-files`, validator scripts and
  `scripts/uv_gate.py`. Their justifications are recorded in the
  [real-process command classification](cmd-mox-adoption.md#real-process-and-unmocked-command-classification).
- Run tests through `make test`. Its recipe sets `PYTHONSAFEPATH=1` so a
  Python 3.12 shim does not resolve `cmd_mox/platform.py` instead of the
  standard library (upstream #425). Direct `.venv/bin/pytest` on Python 3.12
  needs `PYTHONSAFEPATH=1` and `.venv/bin` first on `PATH`.

Known upstream limitations during this adoption are the shim startup regression
(#538), the Python 3.12 bootstrap failure (#425), the missing `python3` on
`PATH` documentation (#535), users' guide contradictions tracked in issues #536
and #537, and runnable guide examples that do not close standard input (#539).
The repository pins the published wheel and does not patch, wrap or reimplement
CmdMox; the `test` recipe's `PYTHONSAFEPATH=1` setting is an interpreter option
that keeps the supported gate working on Python 3.12 while #425 remains open.

To refresh the guides, resolve the new release tag to its commit, check out
that commit, and run `agent-helper-scripts/scripts/vendor_tagged_guides_cli.py`
with the same `--map` arguments. Verify reproducibility in a second output
directory and run the Markdown gates before committing. The full procedure is
under [Refreshing the guides](cmd-mox-adoption.md#refreshing-the-guides).

______________________________________________________________________

## Markdown linting

The repository uses `markdownlint-cli2`, configured by
[`.markdownlint-cli2.jsonc`](../.markdownlint-cli2.jsonc). Keep new Markdown
files within the configured wrapping rules unless the content is a table or
code block covered by the config exceptions.

When adding a new skill with reference documents, `make markdownlint` includes
changed main `SKILL.md` and `references/*.md` files. This avoids shipping
reference-only lint failures.

______________________________________________________________________

## Mermaid validation

The `make nixie` target runs `nixie` against changed Markdown files to validate
Mermaid diagrams. Keep Mermaid diagrams inside Markdown code fences so the
validator can discover them.

______________________________________________________________________

## Ignore rules

The root [`.gitignore`](../.gitignore) intentionally excludes local tool
caches, Python virtual environments, build outputs, Rust targets, and agent
workspace metadata. Skill source, Markdown references, docs, and validation
configuration should remain tracked.

Do not add ignore rules for generated documentation unless the generator output
is reproducible and explicitly outside the published skill package.

## Markdown formatting

Markdown follows the estate's `markdown-formatting-baseline` rule.

- `make fmt` rewrites Markdown with
  `mdtablefix --in-place --git --include-untracked --wrap --renumber --breaks
  --ellipsis --fences`,
  then runs `markdownlint-cli2 --fix "**/*.md"`.
- `make check-fmt` runs the same mdtablefix command with `--check` in place of
  `--in-place`, and fails when any file would change.
- `--git --include-untracked` selects the Markdown files Git tracks plus the
  untracked files Git does not ignore, so a new document is checked before it
  is staged.
- `.markdownlint-cli2.jsonc` carries the canonical markdownlint configuration.
  Keep its `config` entries and `ignores` globs; add repository-specific rules
  or globs beside them.
- CI lints Markdown with `DavidAnson/markdownlint-cli2-action` over
  `**/*.md`.

Install mdtablefix 0.6.1 or later locally with
`cargo binstall --no-confirm mdtablefix@0.6.1`, or
`cargo install --locked mdtablefix@0.6.1`. Install markdownlint-cli2 with
`bun add --global markdownlint-cli2` or
`npm install --global markdownlint-cli2`.

## Running uv through the helper

Every `uv` call in the Makefile goes through `scripts/uv_gate.py`, a copy of
the helper in
[shared-actions](https://github.com/leynos/shared-actions/tree/main/uv_gate).
It cleans the environment, uses the global uv cache, runs offline first, and
goes online at most once, only when uv proves a cache entry, a managed Python
or a Git source is missing. The copy is vendored byte for byte and is never
edited in place: the concordat `uv-gate-baseline` rule audits its digest, so
the repository's file-length and scripting-stack conventions do not apply to
it, and Ruff excludes it. `make prepare` installs the locked environment, and
every gate that runs the project depends on it. A caller's `UV=/path/to/uv` is
honoured by putting that uv's directory on `PATH`, so the executable must be
named `uv`. A Git-sourced tool that is not cached yet needs uv 0.11.28 or
newer; with an older uv, running the tool once with `uvx` warms the cache.
`uv.lock` changes only through a manual `uv lock`; the gates never change it.
