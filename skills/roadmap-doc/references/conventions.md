# Roadmap conventions reference

This reference defines the formatting rules, structural model, and quality
criteria for roadmap documents. Follow these conventions exactly when
generating a roadmap.

## Document structure

A roadmap document has four parts:

1. A title and preamble.
2. A foundational phase (when needed).
3. Vertical-slice phases.
4. A deferred-extensions phase.

### Title and preamble

Open the document with a first-level heading naming the product:

```markdown
# <Product> roadmap
```

Follow with one to three paragraphs that:

- State the purpose of the roadmap and its relationship to the design
  documents.
- Identify the goal source. Explain how phase ideas advance those goals,
  steps test the ideas, and tasks deliver the work.
- Note that the roadmap does not promise dates.
- Cite the primary design document and the location of RFCs or ADRs.

### Goal sources and provenance

Use these rules for both authoring and grooming. Neither requires a ToR
document or installation of the ToR skill. Resolve authority per goal.

1. Cite accepted ToR goals by stable ID and identify the source revision.
   Preserve non-goals and success criteria. Keep definitions upstream.
2. Treat draft goals as provisional unless separately accepted. A draft
   cannot silently supersede accepted intent.
3. Without a ToR, reuse explicit goals from user instructions, project
   briefs, README files, design documents, or the existing roadmap. Cite
   their sources and preserve their actual approval status.
4. Where only indirect evidence exists, label the inference provisional,
   cite the evidence, and state what needs confirmation. If evidence cannot
   support even a tentative goal, flag the gap and continue other work.
   Ask only when the answer changes a material decision. Never require a
   new document, invent approval, or treat implementation as proof of intent.

Keep local goals in a compact “Goals and provenance” section in the
preamble when needed. Reuse stable IDs across edits. For example:

- `G1` (explicit, project brief §2) — help new users obtain a useful result
  sooner. Measure elapsed time to first successful run on a clean checkout.
- `G2` (provisional, inferred from support reports 8 and 11) — help users
  recover from invalid input unaided. Confirm the intended recovery outcome.

A phase may cite both goals. Several phases may test different ways to
advance one goal. When an accepted ToR becomes available, remap equivalent
goals and preserve unresolved differences for review.

### Foundational phase

The first phase is permitted (and usually necessary) to cover architectural
decisions, build infrastructure, and test scaffolding. Even so, frame it as an
idea:

> Idea: if the product settles its core contracts, packaging boundary, and
> build spine before feature work starts, later slices can converge on one
> coherent v1 architecture instead of repeatedly reworking interfaces and
> test scaffolding.

Foundational steps typically cover:

- Ratifying open decisions as ADRs (packaging boundary, scope policy, locale
  policy, transport policy).
- Establishing the repository layout and build system.
- Building the shared test corpus and contract-test scaffolding.

### Vertical-slice phases

Each subsequent phase delivers a usable vertical slice of functionality. Order
slices so that each one builds on the artefacts and contracts of the previous
slice. Prefer domain-oriented slices over tier-oriented ones.

Good slice names describe delivered value:

- "Markdown linting with real spans and safe fixes"
- "Docstrings and documentation comments in source trees"
- "Capability-planned language-aware rules"
- "Team adoption and extension ecosystem"

Bad slice names describe layers:

- "Parser implementation"
- "Backend work"
- "Frontend integration"
- "Testing phase"

### Deferred-extensions phase

Close the roadmap with a phase that collects work the design documents mention
but explicitly defer from the core release. Frame the phase idea as:

> Idea: if the core v1 promise is already trustworthy and boring to operate,
> the project can evaluate broader extensions on their product value instead
> of letting them destabilize the main release.

List deferred items as lightweight steps with one or two tasks each. Cite the
design document sections or RFCs that describe the deferred scope.

## Phase anatomy

A phase is a second-level heading with dotted numbering:

```markdown
## 2. Vertical slice 1: Markdown linting with real spans and safe fixes
```

Immediately below the heading, state the **idea** as a testable hypothesis:

> Idea: if the first vertical slice can lint Markdown with trustworthy spans,
> conservative fixes, and inspectable IR output, the product will already solve
> a real repository problem before docstrings, plugins, or heavier NLP land.

Add a `Goals:` line with one or more stable references and a `Validation:`
line identifying evidence that would support or undermine the hypothesis.
Explain how the idea serves each goal and why this ordering matters. For
enabling work, name the obstacle removed, risk reduced, or capability
unlocked. A task passing its checks cannot establish the wider outcome.

## Step anatomy

A step is a third-level heading with dotted numbering:

```markdown
### 2.1. Prove that Markdown can be flattened into a trustworthy IR
```

Immediately below the heading, state in one to two sentences:

- What question this step answers.
- What the outcome informs (subsequent steps, design choices, scope
  decisions).

Cite the relevant design document sections and RFCs.

A step groups only tasks that serve the same delivery objective. If the tasks
under a step do not share one operational purpose, split the step.

Steps are sequenced so each workstream either unlocks the next one or reduces a
specific class of delivery risk. Steps do not need to be the same size.

## Task anatomy

A task is a checkbox item with dotted numbering:

```markdown
- [ ] 2.1.1. Implement the Markdown IR envelope, `line_index`, region text,
  and `segments` mappings.
  - Requires steps 1.1-1.3.
  - Include source-backed positions, synthetic insertions, and content
    hashes.
  - Success: canonical IR JSON round-trips representative Markdown fixtures
    without span drift.
```

### Task rules

- **Dotted number.** Every headline task carries a dotted number matching its
  phase and step.
- **Checkbox.** Precede every task and sub-task with `[ ]`.
- **Concrete deliverable.** Phrase the task in terms of the capability
  delivered, not an aspiration or research topic.
- **Dependencies.** If the task depends on work outside its immediate
  sequence, cite the dependency using dotted notation on a sub-bullet:
  `Requires 2.3.1.` or `Requires steps 1.1-1.3.`
- **Design citations.** Cite the relevant design document section or RFC on a
  sub-bullet: `See design-doc.md §3.2.` or `See RFC 0001 §6.`
- **Success criteria.** State explicit success criteria on a sub-bullet
  prefixed with `Success:` when the criteria are not immediately obvious from
  the task description. Success criteria must be measurable or observable.
- **Sub-tasks.** Break complex tasks into sub-bullets describing the concrete
  build activities. Sub-tasks are indented under the headline task. They do not
  carry dotted numbers unless the roadmap is very large.
- **Scope.** Keep tasks small enough that each represents a coherent unit of
  delivery. Tasks should be review-sized: small enough for one realistic pull
  request review and broadly comparable in review burden to other tasks in the
  same roadmap. If a task description runs to more than five sub-bullets, it is
  probably two tasks.

### Dependency notation

Use dotted notation for all dependency citations:

| Pattern                     | Meaning                             |
| --------------------------- | ----------------------------------- |
| `Requires 1.1.1.`           | One specific task.                  |
| `Requires 1.1.1 and 1.1.2.` | Two specific tasks.                 |
| `Requires steps 1.1-1.3.`   | All tasks in steps 1.1 through 1.3. |
| `Requires phase 2.`         | Completion of an entire phase.      |

### Design citation notation

Cite design document sections using `§` notation:

```markdown
See design-doc.md §3.2.
See RFC 0001 §6.
See design-doc.md §§5-13.
```

When a task relates to an RFC in its entirety, cite the RFC filename:

```markdown
See RFC 0002.
```

When a task relates to an ADR, cite the ADR filename:

```markdown
See adr-001-packaging-boundary.md.
```

## GIST alignment

The roadmap hierarchy maps directly to the GIST framework:

| Roadmap layer | GIST element | Purpose                                |
| ------------- | ------------ | -------------------------------------- |
| ToR or local  | Goal         | Verifiable outcome or learning aim.    |
| Phase         | Idea         | Testable hypothesis about the product. |
| Step          | Step         | Workstream that tests the idea.        |
| Task          | Task         | Concrete, measurable execution unit.   |

### What makes a good idea (phase)

An idea must be falsifiable. It should describe a bet the project is making:

- Good: "If the same extraction loop extends cleanly from Markdown into
  Python and Rust documentation surfaces, the architecture scales by domain
  rather than by piling on syntax-specific side paths."
- Bad: "Implement docstring support." (This is a wish, not a hypothesis.)

### What makes a good step

A step must have:

- A concrete objective: what will exist when the workstream is complete.
- A learning opportunity: what the step teaches that affects later sequencing
  or design.
- Coherence: all tasks under the step serve the same delivery objective.
- Sequencing value: the step either unlocks the next step or reduces a
  specific delivery risk.

### What makes a good task

A task must be:

- Concrete: it describes a build activity, not an aspiration or status label.
- Measurable: it has observable acceptance criteria.
- Atomic: it can be completed as a coherent unit.
- Review-sized: it adheres to the task-size rule above.
- Traceable: it cites its design-document or RFC origin.

## Vertical-slice design

### Principle

Deliver useful functionality end-to-end in each phase rather than building the
system tier by tier. Each slice should exercise the full stack from input to
output for a specific domain.

### Sequencing heuristics

1. **Contracts and decisions before code.** Unresolved architectural
   decisions cause rework. Settle them in the foundational phase.
2. **Narrowest useful domain first.** Start with the domain that exercises
   the most architecture with the least scope. This is often the simplest input
   format with the most complete design coverage.
3. **Extend, do not rebuild.** Each subsequent slice should reuse and extend
   the loop established by the first slice, not build a parallel path.
4. **Defer what does not block adoption.** Features the design explicitly
   postpones belong in the deferred-extensions phase. Do not let them creep
   into earlier slices.
5. **Validation woven in, not bolted on.** Test scaffolding, performance
   probes, and debugging surfaces appear as tasks within each slice, not as a
   separate "testing phase" at the end.

### Cross-cutting concerns

Some work (caching, performance, debugging, documentation) touches every slice.
Handle these by including relevant tasks in each slice rather than collecting
them into a cross-cutting phase. The principle: each slice should be
independently useful and independently testable.

### Testing philosophy

Testing is a development activity, not a delivery artefact. Apply these rules
when deciding how to represent testing in the roadmap.

**Do not create tasks for unit or behavioural tests.** These are a normal part
of implementing any task. A task should not exist solely to add tests; the
tests are implied by the task's acceptance criteria. Where specific outcome
testing is expected and may not be inferred from the task description, state it
as a `Success:` criterion on the headline task rather than as a separate task.

**Weave formal methods into development tasks.** Model checking, property-based
testing, and prover integration belong alongside the work they validate.
Developers should reach for these tools as a matter of course, not as an
afterthought. A dedicated hardening task is appropriate only when the scope of
model checking, lemma or axiom proofs, or invariant coverage clearly exceeds
what a single PR can absorb alongside its implementation work.

**E2E and combinatorial tests warrant their own tasks.** End-to-end suites —
especially those covering multiple flags, features, or integration points in
combination — cannot be collapsed into a single implementation task. Treat them
as first-class deliverables and size them accordingly. Combinatorial flag
coverage and multi-feature integration scenarios are especially high-value and
should be encouraged explicitly.

**Ask what testing gives real confidence.** When scoping a step, consider what
evidence would genuinely convince users and library consumers that the outcome
is correct and safe to depend on. Tests that answer that question belong in the
roadmap. Tests that exist only to satisfy a coverage metric or to check a box
do not.

## Formatting rules

### Markdown conventions

- First-level heading for the document title only.
- Second-level headings for phases.
- Third-level headings for steps.
- Bullet items with checkboxes for tasks and sub-tasks.
- Blank lines before and after lists and fenced code blocks.
- Sentence-case headings throughout.
- 80-column paragraph wrapping.
- `-` as the bullet character.
- Oxford comma where it aids comprehension.

### Numbering

- Phases: `1.`, `2.`, `3.`, …
- Steps: `1.1.`, `1.2.`, `1.3.`, …
- Tasks: `1.1.1.`, `1.1.2.`, `1.1.3.`, …

Numbering appears in the heading or bullet text, not as Markdown ordered-list
syntax.

### Spelling

British English, Oxford spelling:

- -ize (organize, recognize), not -ise.
- -yse (analyse, paralyse), not -yze.
- -our (colour, behaviour), not -or.
- -re (centre, fibre), not -er.
- "outwith" and "caveat" are acceptable.
- US spelling for API identifiers (e.g. `color`).

## Structural example

The following skeleton illustrates the expected document structure. It is not a
complete roadmap; it shows the shape, not the substance.

```markdown
# Widgetron roadmap

This roadmap translates the current design and RFC set into an
outcome-oriented delivery sequence. It does not promise dates. Each phase
carries one testable idea at the GIST level. The steps underneath that phase
work toward validating or falsifying the idea, answering specific sequencing
questions, and leaving behind usable functionality rather than another
horizontal layer.

The accepted Widgetron ToR (revision 2, §6.1) defines `G1` (preserve source
fidelity) and `G2` (help users diagnose malformed widgets). Section 7 defines
the fidelity and diagnostic checks.

## 1. Foundational contracts and build spine

Idea: if Widgetron settles its core contracts and build spine before feature
work starts, later slices can converge on one coherent v1 architecture.

Goals: G1, G2.

Validation: Try both valid and malformed fixtures through the agreed
contracts. Lost source positions or unrepresentable errors would force
contract changes before the first slice.

### 1.1. Ratify the v1 contracts that would otherwise force rework

This step answers what Widgetron v1 will and will not promise. Its outcome
informs the repository layout, public interfaces, and first release scope.
See widgetron-design.md §§3-5 and docs/rfcs/.

- [ ] 1.1.1. Record the transport-boundary decision as an ADR.
  - Decide between gRPC and HTTP/JSON.
  - Success: one accepted ADR defines the transport for all later work.
- [ ] 1.1.2. Record the v1 scope decisions.
  - Requires 1.1.1.
  - Confirm feature-flag policy, locale support, and API versioning.
  - Success: the v1 promises match widgetron-design.md §5.

### 1.2. Establish the repository skeleton and CI

This step answers whether the intended layout can support local development
and release builds. See widgetron-design.md §8.

- [ ] 1.2.1. Create the package structure.
  - Requires 1.1.2.
  - Success: the repository shape matches the intended architecture.
- [ ] 1.2.2. Wire CI to the build structure.
  - Requires 1.2.1.
  - Success: CI exercises the same boundary as local development.

## 2. Vertical slice 1: Core widget pipeline

Idea: if the first vertical slice can ingest, transform, and render a basic
widget with faithful source tracking, users can locate transform errors in
their original input.

Goals: G1, G2.

Validation: Compare rendered spans with the original fixtures and check
whether users can locate the offending input from the diagnostics alone.

### 2.1. Prove the transform pipeline produces faithful output

This step answers whether the core transform preserves source fidelity. See
widgetron-design.md §§6-7 and RFC 0001.

- [ ] 2.1.1. Implement the ingestion and transform pipeline.
  - Requires steps 1.1-1.2.
  - Cover standard widget types and malformed input.
  - Success: golden fixtures round-trip without data loss.
- [ ] 2.1.2. Add error recovery for malformed input.
  - Requires 2.1.1.
  - Success: malformed widgets produce diagnostics, not crashes.

### 2.2. Deliver the day-one CLI loop

This step answers whether the CLI contract supports normal usage. See
RFC 0002.

- [ ] 2.2.1. Implement the primary CLI command.
  - Requires 2.1.1.
  - Success: the command is useful on real repositories.
- [ ] 2.2.2. Add machine-readable output.
  - Requires 2.2.1.
  - Success: JSON output is stable and documented.

## 3. Deferred extensions after the core v1 promise

Idea: if the core v1 promise is already trustworthy and boring to operate,
the project can evaluate broader extensions on their product value instead of
letting them destabilize the main release.

Goals: G1.

Validation: Defer promotion if advanced fixtures lose source fidelity
or regress the core checks in ToR §7.

### 3.1. Evaluate advanced widget types

- [ ] 3.1.1. Decide whether animated widgets graduate from preview.
  - Requires phase 2 completion.
  - See widgetron-design.md §12.
```

## Anti-patterns to avoid

### Layer cake

Phases named after technical tiers ("Parser", "Engine", "CLI", "Tests") rather
than delivered value. Restructure so each phase delivers a usable slice.

### Passive headings

Steps that are just organizational labels ("Backend changes", "Other tasks")
rather than workstreams with delivery objectives. Every step must answer a
question.

### Aspirational tasks

Tasks phrased as intentions ("Improve error handling") rather than deliverables
("Implement structured error recovery for malformed input with golden-file
regression tests"). Rewrite with concrete acceptance criteria.

### Orphaned scope

Design document sections or RFCs with no corresponding roadmap tasks. Either
add tasks or note the deferral explicitly.

### Hidden dependencies

Tasks that assume prior work without citing it. Every cross-step dependency
must use dotted notation.

### Mechanical step sizing

Steps that all have the same number or size of tasks. Steps should follow the
shape of the workstream, not an artificial template. A stream of uniformly
sized steps should trigger a review of whether the task boundaries are too
large, too small, or grouped for visual symmetry instead of pull request
reviewability. Tasks should be review-sized because they become pull request
review units; steps may vary because they represent workstreams with natural
boundaries.

### Date commitments

Roadmaps must not promise dates, durations, or timeframes. Development effort
should stay review-sized at the task level, but the roadmap does not predict
calendar time.

### Unit test tasks

A standalone task whose sole purpose is to write unit or behavioural tests.
Unit and behavioural testing is part of normal development, not a separate
deliverable. Add a `Success:` criterion to the relevant implementation task
instead.

### Testing theatre

Tasks that add tests because they satisfy a metric or check a box, rather than
because they provide meaningful confidence. Before including a test task, ask:
what will users or library consumers now know that they did not know before? If
there is no clear answer, the task should not exist.

### Isolated proving step

A dedicated step or phase for model checking, formal proofs, or property-based
testing, divorced from the implementation tasks they validate. Weave these
activities into the relevant delivery tasks. A hardening task is acceptable
only when the proving scope — covering lemmas, axioms, or invariants — clearly
exceeds what can be absorbed in a single implementation PR alongside its other
work.

### Missing E2E or combinatorial coverage

A roadmap that omits end-to-end or combinatorial test tasks where they are
genuinely needed. When a feature surface involves multiple flags or interacting
subsystems, the combinatorial test suite is a first-class deliverable and
should appear as an explicit task, not as an implied afterthought.
