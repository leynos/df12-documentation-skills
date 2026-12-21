# Migration guide: v0.2.0 to v0.3.0

_Moving `terms-of-reference-doc` and `tech-design-doc` toward proportionate
obligations and broader prior-art research, and adding `release-notes` for
reader-facing GitHub release bodies._

______________________________________________________________________

## Who should read this

Read this if the `terms-of-reference-doc`, `tech-design-doc`, `roadmap-doc`,
`roadmap-grooming` or `release-notes` skill is used from this repository, or
the documents they produce are reviewed. The two design skills now require
every proposed obligation to state what it achieves, and both research current
practice and prior art regardless of commercial intent. Terms of reference
place existing solutions and prior art where market context appeared, and
success criteria include learning outcomes alongside commercial ones only where
the project pursues them. `release-notes` compiles the reader-facing release
body and can update an existing GitHub release body when explicitly requested.

## Impact at a glance

| Priority    | Area                         | What to do                                                                                                                             |
| ----------- | ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Required    | Obligations                  | State the decision, failure, property, or external requirement each obligation serves.                                                 |
| Required    | Prior art                    | Research existing solutions and earlier attempts even when the project has no commercial aim.                                          |
| Required    | Alexandria searches          | Approve a search before it exceeds 10 credits, or when its cost cannot be bounded.                                                     |
| Required    | Terms of reference structure | Replace the market-context section with existing solutions and prior art.                                                              |
| Recommended | Controls                     | Challenge proposed controls and gates that imitate another project without evidence of benefit.                                        |
| Recommended | Success criteria             | Record learning outcomes only when the project pursues them, and include commercial measures only when it pursues commercial outcomes. |
| Required    | GIST goal tracing            | Give ToR goals stable IDs and add `Goals:` and `Validation:` to each roadmap phase. Roadmaps can proceed without a ToR.                |
| Optional    | Stakeholder map              | Use a stakeholder mapping table when it clarifies distinct concerns or decision rights.                                                |
| Optional    | Release notes                | Use `release-notes` for reader-facing GitHub release bodies, separate from `changelog` curation.                                       |

_Table 1: Obligations when moving from v0.2.0 to v0.3.0._

## 1. State what each obligation achieves

Both skills now carry a general anti-cosplay rule. For each proposed
obligation, name the decision it informs, failure it prevents or detects,
property it establishes, or external requirement it satisfies. Choose the least
burdensome effective mechanism for the project's actual participants and
practices. Never invent roles, approvals, commercial targets, or gates to
imitate another project. Explicit requirements and engineering rigour remain in
force, and ceremony that serves none of these purposes is omitted without an
exemption record.

### Before

```text
Add an architecture board approval gate and a weekly compliance digest to
match the governance of the reference project.
```

### After

```text
Record the approved decision in the architecture decision record (ADR) that
already holds authority. Add an
approval gate only where a decision or external requirement needs one.
```

The
[problem contract](../skills/terms-of-reference-doc/references/problem-contract.md)
and the
[architecture contract](../skills/tech-design-doc/references/architecture-contract.md)
apply the rule to specific records. Distinguish a desired outcome from a
prerequisite: unless a requirement makes adoption a gate, assess integration
against representative consumers and evaluate uptake separately. Distinguish
evidence of behaviour from proxies: exercise the invariant an ADR describes
rather than digesting the ADR, and exercise the consumer boundary rather than
counting adopters. Inherited controls that still apply remain mandatory; flag
conflicts with their source for resolution.

## 2. Broaden prior-art research

Both skills investigate current practice, adjacent solutions, research,
standards, and earlier attempts. In `terms-of-reference-doc`, the former
"Market context" section is now "Existing solutions and prior art". Background
asks what prompted the work, and an experiment states what it aims to discover
even when an existing tool solves the practical job. Success criteria gain a
learning category; commercial success applies only when the project pursues
commercial outcomes.

In `tech-design-doc`, research follows those findings or starts directly when
none exist. Record which mechanism transfers, which assumption differs, and
what needs testing. Retain findings that inform a choice, expose a risk, or
motivate an experiment. Report the search scope and uncertainty when evidence
is sparse; a limited search cannot establish novelty.

### Before

```text
## 3. Market context

No direct competitor exists. The product is better than manual spreadsheets.
```

### After

```text
## 3. Existing solutions and prior art

Current practice relies on manual spreadsheets and a small script. The script
handles single-writer queues well, but its ordering assumptions need testing
for multiple writers.
```

### Research indexes and provider records

When the Firecrawl MCP server is connected, both skills use its Research Index
for published studies and its Developer Index for implementation reports. They
use Alexandria when one provider record can answer a specific question;
[section 3](#3-approve-paid-alexandria-searches) covers its cost.

- When an index is unavailable, the skills use accessible publications,
  repositories and release records, and record the coverage gap.
- Both skills stop searching when further results repeat the same evidence.
- `tech-design-doc` checks each disputed design choice against the target
  workload. It records a material mismatch as a risk or a measurable experiment.
- `terms-of-reference-doc` treats external reports as prompts for questions.
  Only evidence about the intended users shows that they share the problem.

## 3. Approve paid Alexandria searches

Decide who answers when a skill asks to spend Firecrawl credits. Expect a
request for approval before one Alexandria search exceeds 10 credits, or when
its cost cannot be bounded. The total covers batches and follow-up calls. This
is an instruction to the agent, not a billing limit. The agent should not run
that search until someone approves it.

## 4. Review document structure and prompts

Terms-of-reference prompts no longer ask whether the work is commercially
timely or what an imagined competitor would ship. They ask what prompted the
work, what can be learned, how the job is handled today, and what would make
the work worthwhile. A stakeholder mapping table is optional: use one when it
clarifies distinct concerns or decision rights, and a short sentence when a
single maintainer is involved.

The shared
[editing checklist](../skills/tech-design-doc/references/editing-checklist.md)
applies the anti-cosplay rule to obligations the document creates. Remove a
proposed gate that changes no decision, assurance, or required outcome;
preserve sourced obligations and flag disputed ones.

## 5. Trace roadmap ideas to goals

`terms-of-reference-doc` now gives each GIST goal a stable ID and links it to
observable success criteria or an open question about measurement. Add IDs to
goals in existing ToRs. `roadmap-doc` and `roadmap-grooming` cite the goal IDs
each phase's idea advances, and record validation for that idea. The roadmap
preamble records local goals in “Goals and provenance” when needed. Without a
ToR, reuse explicit goals from instructions or project documents. Where only
indirect evidence supports a goal, label it provisional, cite the evidence, and
state what needs confirmation. When a ToR arrives, reconcile equivalent local
goals to accepted IDs and preserve unresolved conflicts.

### Before

The ToR asks for faster onboarding. The roadmap says only “Add a setup wizard”,
so finishing the wizard could be mistaken for success.

### After

The accepted ToR defines `G1` as reducing the median time from a clean checkout
to a first successful run for new users.

```text
Idea: A setup wizard helps new users complete their first run sooner.
Goals: G1.
Validation: Compare median first-run times with and without the wizard.
An unchanged or longer time challenges the idea and leaves G1 open.
```

## 6. Use `release-notes` for GitHub release bodies

[`release-notes`](../skills/release-notes/SKILL.md) compiles a reader-facing
narrative from the release-tagged source, the relevant comparison range,
distribution evidence and migration guidance. Use `changelog` for the curated
`CHANGELOG.md` entries; use `release-notes` for the public GitHub release body.
Drafting or reviewing notes does not modify GitHub. Posting requires an
explicit request and updates only the body of the existing verified release;
creating releases, moving tags, changing publication state or altering assets
remains outside the skill.

### Before

```text
Paste the generated pull request list into the GitHub release body.
```

### After

```text
Use `release-notes` to compile a reader-facing narrative from the tagged
source and distribution evidence. Post it to the existing release body only
after explicit authorization.
```

## What does not need to change

- Existing documents whose obligations already name a decision, risk,
  property, or sourced requirement need no rewrite.
- Explicit requirements and mandated controls remain in force. Conflicts are
  flagged to their source rather than removed by the author.
- The ExecPlan contract and handoff mechanics are unchanged.
- Source-API compatibility exclusions and every repository gate are unchanged.
- `changelog` remains the workflow for `CHANGELOG.md`; `release-notes` is
  additive and does not replace it.

## Migration checklist

- [ ] Name the purpose of each proposed obligation.
- [ ] Challenge proposed controls against evidence of behaviour rather than
  proxies.
- [ ] Replace "Market context" with "Existing solutions and prior art".
- [ ] Research prior art regardless of commercial intent and record what each
  finding teaches.
- [ ] Decide who approves Alexandria searches that would exceed 10 credits or
  whose cost cannot be bounded.
- [ ] Reframe background and success criteria for learning and non-commercial
  projects.
- [ ] Give ToR goals stable IDs and link them to measures or open questions.
- [ ] Record roadmap goal sources and provenance, and cite goal IDs and
  validation for each phase idea. Label evidence-based inferences provisional.
- [ ] Keep stakeholder mapping tables only where they clarify concerns or
  decision rights.

## Optional adoption checklist

- [ ] Use `release-notes` for GitHub release bodies and obtain explicit
  authorization before posting.

## Common errors and fixes

- **Error:** a phase proposes a solution without identifying a goal.
  - **Fix:** Add `Goals:` and `Validation:` using a supported outcome. If
    evidence is missing, flag the gap and continue with supported phases.

- **Error:** a proposed gate or register exists only to imitate another
  project's process.
  - **Fix:** Name the decision, failure, property, or external requirement it
    serves, or remove it. Preserve anything an explicit requirement mandates.
- **Error:** prior-art research is skipped because the project is experimental
  or non-commercial.
  - **Fix:** Research current practice, adjacent solutions, and earlier
    attempts anyway; record what the comparison can teach.
- **Error:** a claimed deficiency rests on a claim that no prior art exists.
  - **Fix:** Report the search scope and uncertainty instead. A limited search
    does not establish novelty.
- **Error:** an adoption target is used as an integration acceptance gate.
  - **Fix:** Assess integration against representative consumers and evaluate
    adoption separately unless a requirement makes it a gate.
- **Error:** release notes are posted without explicit authorization, or a
  release is created, republished or retagged.
  - **Fix:** Draft the narrative with `release-notes`, obtain an explicit
    request before posting, and update only the verified existing release body.
    Creating, republishing or retagging a release remains outside the skill
    regardless of authorization.
