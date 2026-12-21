# Users' Guide

*How to use df12 documentation workflow skills together.*

This guide is for documentation practitioners using the skills in this
repository to prepare problem statements, branch hand-offs, commit history and
pull request review surfaces. It gives the operating flow; each skill file
remains the authority for detailed rules.

______________________________________________________________________

## Workflow overview

Use the skills as a sequence rather than isolated snippets:

1. Use
   [`terms-of-reference-doc`](../skills/terms-of-reference-doc/SKILL.md) before
   solution work when the problem space is not yet explicit.
2. Draft or update the downstream documentation artefact in the target
   repository.
3. Use [`roadmap-doc`](../skills/roadmap-doc/SKILL.md) to create a roadmap, or
   [`roadmap-grooming`](../skills/roadmap-grooming/SKILL.md) to maintain a
   living roadmap that already exists.
4. Validate the edited files with the repository's documented gates.
5. Use [`commit-message`](../skills/commit-message/SKILL.md) to write a
   file-backed Git commit message.
6. Use [`pr-creation`](../skills/pr-creation/SKILL.md) to prepare the pull
   request title and description from the full branch diff.

At release time — a separate cadence from per-branch work — use
[`changelog`](../skills/changelog/SKILL.md) to curate `CHANGELOG.md` from the
commits and pull requests in the release range, then commit the changelog edit
before creating the git tag. Use
[`release-notes`](../skills/release-notes/SKILL.md) to compile the
reader-facing narrative and, when requested, post it to the existing GitHub
release without changing publication state.

This keeps the branch narrative consistent from local commit to pull request
review, and from pull request to released changelog entry.

```mermaid
flowchart TD
    A[Start documentation work] --> B{Problem space explicit?}
    B -- No --> C[Run terms-of-reference-doc]
    C --> D[Draft or update downstream doc artefact]
    B -- Yes --> D
    D --> E{Roadmap exists?}
    E -- No --> F[Run roadmap-doc]
    E -- Yes --> G[Run roadmap-grooming]
    F --> H[Validate edited files against repo gates]
    G --> H
    H --> I[Run commit-message]
    I --> J[Run pr-creation]
    J --> K[Pull request ready for review or draft]
```

Screen reader caption: Documentation work starts by checking whether the
problem space is explicit. If it is not, run `terms-of-reference-doc` before
drafting or updating the downstream document. If it is explicit, go directly to
the downstream document. Roadmap work then branches between `roadmap-doc` for a
new roadmap and `roadmap-grooming` for an existing living roadmap. Then
validate the edited files against the repository gates, run `commit-message`,
run `pr-creation`, and leave the pull request in the appropriate
ready-for-review or draft state.

______________________________________________________________________

## Terms of reference

Use [`terms-of-reference-doc`](../skills/terms-of-reference-doc/SKILL.md)
before technical design or roadmap work when the project needs a defensible
statement of why it exists, who it serves and what sits outside scope.

The skill produces `docs/terms-of-reference.md` unless the user specifies a
different target. It is an elicitation-led workflow: first read prior art, then
build a provisional sketch with `[KNOWN]`, `[ASSUMED]` and `[OPEN]` claims,
resolve the gaps one question at a time, and only then consolidate the draft.

Terms of reference belong to the problem space, not the solution space. They
capture domain context, existing solutions and prior art, users and
stakeholders, job-to-be-done, goals, non-goals, success criteria, hard
constraints, assumptions, dependencies and open questions. Architecture,
implementation sequence and technology choices should move to downstream design
or roadmap documents.

Prior-art research covers current practice, adjacent solutions, research,
standards, and earlier attempts, regardless of commercial intent. Background
records what prompted the work, including learning or non-commercial goals.
Success criteria may cover user-facing, operational, or learning outcomes;
commercial measures apply only when the project pursues them. Stakeholder
mapping uses a table only where it clarifies distinct concerns or decision
rights. Every proposed obligation names the decision, failure, property, or
external requirement it serves, and the least burdensome effective mechanism is
preferred.

When connected, Firecrawl MCP can find published work through the Research
Index and implementation reports through the Developer Index. Alexandria can
provide a specific provider record when its coverage fits. The skill checks
provider terms, scope, and cost, and asks before a search exceeds 10 credits or
when its cost cannot be bounded. External reports inform questions for users.
They do not establish what the intended users need.

The skill hands downstream a traceable contract rather than a summary. Material
goals, constraints, success criteria, assumptions, and open questions carry
stable project-local identifiers that a revision preserves rather than silently
redefines. Evidence, approval, and delivery state stay separate records, so a
claim supported within its stated scope is not mistaken for an accepted
decision or for delivered work. Each dependency record names the capability,
provider, availability condition, and the work it gates. Source-API
compatibility machinery is excluded for private, test-only, pre-1.0, and
unreleased APIs, which change together with their callers; persisted data and
wire formats are assessed separately.

The ToR defines GIST Goals. Each goal has a stable ID and linked success
criteria or an explicit open question about measurement.

Use the finished terms of reference as the upstream input for
[`tech-design-doc`](../skills/tech-design-doc/SKILL.md) and
[`roadmap-doc`](../skills/roadmap-doc/SKILL.md). If it introduces domain terms
that are not already in `docs/context.md`, list those as companion context
additions during hand-off.

______________________________________________________________________

## Technical design

Use [`tech-design-doc`](../skills/tech-design-doc/SKILL.md) to turn settled
problem-space intent into an evidence-backed design. The skill pins a
conformance basis to the upstream revisions the design answers, separates the
baseline from the target and records each gap with a disposition, derives views
from named stakeholder concerns rather than illustrating the architecture for
its own sake, and states governing principles it has discovered rather than
invented. Its verification plan names the invariants, methods, and external
assumptions that discharge each obligation, and argues that those obligations
are non-vacuous: a check that cannot fail demonstrates nothing about the
property it claims.

During research the skill examines existing solutions and prior art alongside
standards and literature, recording which mechanisms transfer, where
assumptions differ, and what needs testing. Those findings feed design choices
and risks rather than forming a separate survey.

For each disputed design choice, research checks published results and
implementation experience against the target workload. Material mismatches
become risks or measurable experiments. Authors can use the Research and
Developer Indexes when connected, and Alexandria when an approved provider
record can answer a specific question. If an index is unavailable, use
accessible publications, repositories, and release records, and record the
coverage gap.

The skill applies a general anti-cosplay rule. Every proposed obligation must
name the decision it informs, failure it prevents or detects, property it
establishes, or external requirement it satisfies. It selects the least
burdensome effective mechanism for the project's participants and practices,
omits ceremony that serves none, and preserves explicit requirements and
engineering rigour. The
[architecture contract](../skills/tech-design-doc/references/architecture-contract.md)
challenges proposed controls by distinguishing evidence of behaviour from
proxies: exercise the invariant an ADR describes rather than digesting the ADR,
or test a consumer boundary rather than counting adopters.

The skill's contract with `execplans` divides responsibility: the design owns
intent and verification obligations, and the plan owns execution. A deviation
discovered during implementation is recorded in the plan's `Decision log`, and
the plan enters `BLOCKED` until the authoritative upstream artefact accepts the
change; the plan reaches `COMPLETE` only after that reconciliation is recorded
upstream. Design acceptance is not implementation approval, so the plan maps
the handoff to its `Conformance basis`, `Verification plan`, milestones, and
acceptance evidence without inventing approvals or past results.

______________________________________________________________________

## Tutorials and how-to guides

Use [`tutorial-howto-doc`](../skills/tutorial-howto-doc/SKILL.md) when the
downstream artefact is practical, action-oriented documentation: a tutorial
that teaches a newcomer, or a how-to guide that helps a competent user finish a
task. It is the user-facing counterpart to the upstream
`terms-of-reference-doc` and `tech-design-doc`: those settle why the product
exists and how it is built; this documents the product as it is in the user's
hands.

The skill's first move is classification. A reader is either *at study*
(acquiring a skill → tutorial) or *at work* (applying a skill → how-to), and
the two needs demand different documents. Conflating them is the most common
failure in practical documentation, so the skill states the verdict — tutorial
or how-to — before drafting, and proposes a split when a single request bundles
both.

It then drives a test-the-path workflow: scope the single learning journey or
the single real-world goal, walk the path end to end and capture the *actual*
output, draft to the matching anatomy, edit out blurred boundaries (explanation
creeping into a tutorial, teaching creeping into a how-to), and hand off with
links to reference and explanation. Theory and exhaustive option lists are
linked, never inlined.

The skill is grounded in, and credits, the Diátaxis framework by Daniele
Procida, Carroll's minimalism, Gagné's events of instruction and cognitive load
theory; the grounding and full attribution live in
[`pedagogy-and-prior-art.md`](../skills/tutorial-howto-doc/references/pedagogy-and-prior-art.md).
It deliberately writes only the two action-oriented modes — reference and
explanation are out of scope and are linked rather than absorbed.

______________________________________________________________________

## Localization documentation

Use [`localization-docs`](../skills/localization-docs/SKILL.md) to create,
update, or review a coordinated localization documentation set. It produces
`docs/localization-styleguide.md`, `docs/localization-glossary.md`, and
`docs/translators-guide.md` by default, or maintains their existing equivalents.

The style guide owns voice, tone, and writing mechanics. The glossary owns
terminology and per-locale register decisions, using Netsuke's exact `title`,
`preferred`, `allowed`, and `forbidden` columns. The translator's guide owns
catalogue mechanics, the locale registry, selection and fallback, contribution
steps, validation, and runtime limitations. The skill cross-links these owners
rather than duplicating policy across the three documents.

Install the folder with its bundled references; it has no companion-skill
dependency:

```bash
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills"
cp -R skills/localization-docs "${CODEX_HOME:-$HOME/.codex}/skills/"
```

Invoke it explicitly, for example:

```text
Use $localization-docs to create the localization style guide, glossary,
and translator's guide for this repository, following the Netsuke model.
```

For an existing set, scope the change without starting again:

```text
Use $localization-docs to update the glossary's locale register notes.
Inspect the companion guides and report any consistency changes needed.
```

The skill inspects real catalogues, call sites, registries, and tests before
writing implementation claims. It preserves region and script variants,
separates numeric plural support from valid FTL syntax, and distinguishes bidi
isolation from output direction. Unverified terminology remains an explicit
review question, not an invented approved translation.

The scope is documentation authoring, not catalogue translation, runtime
repair, or automatic linguistic-oracle execution. Documentation uses British
Oxford English; source and target catalogues retain their own verified language
policy. Read the bundled references for the detailed workflow:

- [document contracts](../skills/localization-docs/references/document-contracts.md)
- [Netsuke model](../skills/localization-docs/references/netsuke-model.md)
- [verification protocol](../skills/localization-docs/references/verification.md)

______________________________________________________________________

## Roadmaps

Use [`roadmap-doc`](../skills/roadmap-doc/SKILL.md) to author a new GIST
(Goals, Ideas, Steps, Tasks) roadmap from design documents, Requests for
Comments (RFCs), and Architectural Decision Records (ADRs). It owns the roadmap
grammar, formatting, dependency notation, and anti-pattern checks in
[`conventions.md`](../skills/roadmap-doc/references/conventions.md).

Each phase tests an Idea and cites the Goals it advances. Both roadmap skills
work without a ToR. Use explicit goals from other sources or record
evidence-backed inferences as provisional in the roadmap preamble. When a ToR
arrives, reconcile references and flag conflicts without losing work.

Use [`roadmap-grooming`](../skills/roadmap-grooming/SKILL.md) after execution
has started and a living roadmap begins to accrete audit findings, review
follow-ups, dogfooding fixes, refactoring fragments, hardening work, or new
feature ideas. The skill classifies work by kind, keeps capability work out of
refactoring and hardening phases, folds single-task findings into coherent
steps, and separates genuine debt from manufactured audit churn.

`roadmap-grooming` is a dependent workflow, not a standalone grammar. Single
skill installs must include both `skills/roadmap-doc` and
`skills/roadmap-grooming` so triggered agents can read the required conventions
before maintaining a roadmap.

______________________________________________________________________

## Commit messages

Use [`commit-message`](../skills/commit-message/SKILL.md) when staging or
committing documentation changes.

The skill requires a temporary message file and `git commit -F`. This avoids
inline shell quoting problems, accidental command substitution and unreadable
multi-line `git commit -m` invocations. The sole exception is a fixed,
single-line message on an empty commit that starts CI, which may use
`git commit --allow-empty -m` when nothing is staged.

A good commit message states the behavioural or documentation effect first,
then explains why the change was needed when that is not obvious from the
summary.

______________________________________________________________________

## Pull request descriptions

Use [`pr-creation`](../skills/pr-creation/SKILL.md) when opening or revising a
pull request.

The skill requires new pull requests to be created as drafts unless the user
explicitly asks for a ready-for-review PR. When revising an existing pull
request, preserve its current draft or ready state unless the user explicitly
asks for that state to change.

The description must cover the full branch, not only the latest commit. Start
with what changed and why, then give reviewers purpose-first entrypoints into
the files they should read.

Write the pull request body to a temporary Markdown file with a single-quoted
heredoc delimiter before passing it to GitHub tooling. This protects the
description from shell expansion of variables, command output, backticked code
spans and escape sequences.

Prefer the GitHub app when it is available. Use GitHub CLI only when the app is
unavailable or cannot perform the required pull request operation.

______________________________________________________________________

## Release notes

Use [`changelog`](../skills/changelog/SKILL.md) when cutting a new release,
curating changelog entries between two tags, promoting a prerelease to stable,
or documenting a yanked release.

The skill maintains `CHANGELOG.md` in the Common Changelog style: releases
sorted latest-first by Semantic Versioning, ISO 8601 dates, four allowed
categories (`Changed`, `Added`, `Removed`, `Fixed`), `**Breaking:**` prefixes
on breaking entries, and a linked reference on every line. There is no
`Unreleased` section: pending changes live in commits and pull requests until
the release is cut, and the entry is curated at that moment.

The workflow assumes the upstream artefacts produced earlier in this guide:

1. After the pull request lands and the release tag is ready, gather the
   commit range between the previous tag and `HEAD` (or between the two tags
   being documented), along with the merged pull requests in that range.
2. Curate, do not paste. Strip dotfile changes, dev-only dependency bumps and
   purely cosmetic edits. Rephrase commit subjects so different contributors'
   wording converges. Merge related commits into single entries with multiple
   references.
3. Write each entry in the imperative mood, one line, with at least one
   Markdown-linked reference (commit, pull request, issue or external ticket).
   Use `**Breaking:**` for breaking changes and place them before non-breaking
   changes within their category.
4. Commit the changelog edit using
   [`commit-message`](../skills/commit-message/SKILL.md) before creating the
   git tag, so the tag points at a commit whose `CHANGELOG.md` already
   describes it.

The skill explicitly rejects Conventional Commit prefixes inside entries,
`Unreleased` sections, `[YANKED]` tags and regional date formats. Where a
release has no real change content (initial release, stable promotion of a
prerelease, fully yanked release), use a single-sentence italicized notice in
place of the change groups.

Use [`release-notes`](../skills/release-notes/SKILL.md) for the public-facing
GitHub release body, a different artefact from the changelog. Compile the
narrative from the release-tagged source, relevant comparison range,
installation assets, and migration and verification evidence. Lead with what
the release does for its users; group material changes by capability, show a
worked example where appropriate, and explain upgrade requirements and current
boundaries. Scale the narrative down for a small patch release. For an
explicitly requested existing untagged draft release, use the agreed candidate
commit as the source instead of a tag, and label the resulting notes
provisional.

Draft or review without writing to GitHub unless the request explicitly
authorizes posting. When posting, verify the exact existing release, preserve
its warnings and credits, update only its body, and read back the result. Do
not create or move tags, create or publish releases, or alter release assets or
metadata.

______________________________________________________________________

## Review references

Follow the `pr-creation` skill contract for issue and roadmap references. For
issue-based pull requests, use `ISSUE-<number>: <short-description>` as the
title format and include `Closes ISSUE-<number>` in the description. If using
GitHub issue numbers, use `Fixes #<number>` instead.

For roadmap-task pull requests, use `TASK-<id>: <short-description>` as the
title format. Include an `Implements TASK-<id>` line in the description, plus a
brief bullet explaining how the change satisfies the task.

If an execplan exists, link it from the pull request description and state
whether the branch implements it or carries a pre-implementation plan.

Use Markdown links for every file mentioned in the pull request description.
Prefer commit-specific links after the branch has been pushed.

______________________________________________________________________

## Skill manifests

Each skill is a directory containing a `SKILL.md` whose YAML frontmatter is an
Agent Skills manifest. The manifest `name` is the discovery name that a strict
loader uses; a manifest without it is not discoverable, and a directory whose
name differs from the manifest `name` fails validation. Every shipped skill
directory matches its manifest `name`, so a skill can be referred to by the
same identifier on disk and at the point of discovery.

`make lint` validates every shipped manifest, so a malformed or non-conformant
manifest cannot be shipped. See the
[Developers' Guide](developers-guide.md#skill-manifest-validation) for the
targets and the dependency declarations behind them.

______________________________________________________________________

## Migration guides

Each release that changes observable behaviour carries its own migration guide.
For the contract-aligned guidance in the terms-of-reference and
technical-design skills, see the
[v0.2.0 migration guide](v0-2-0-migration-guide.md). For the proportionate
obligations and broader prior-art research in the same skills,
[roadmap goal tracing](v0-3-0-migration-guide.md#5-trace-roadmap-ideas-to-goals),
and the new [`release-notes`](../skills/release-notes/SKILL.md) skill, see the
[v0.3.0 migration guide](v0-3-0-migration-guide.md). Its
[research section](v0-3-0-migration-guide.md#research-indexes-and-provider-records)
covers the research indexes, and its
[approval section](v0-3-0-migration-guide.md#3-approve-paid-alexandria-searches)
covers paid provider searches.

## Validation evidence

Record validation commands in the pull request description after the review
walkthrough. For skill documentation changes, the usual focused checks are:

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
markdownlint-cli2 README.md skills/<skill-name>/SKILL.md
git diff --check
```

Run broader repository gates when the project defines them. If a broader gate
fails on pre-existing files outside the branch scope, report that clearly and
keep the focused evidence for touched files visible.

For this repository's own maintenance gates, see the
[Developers' Guide](developers-guide.md).
