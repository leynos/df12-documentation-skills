---
name: tech-design-doc
description: Create a technical design or architecture document from a problem statement, product brief, or rough system concept.
---

# Technical design document generation

A skill for producing rigorous technical design documents from problem
statements, product briefs, or rough concepts.

## Before starting

Read `references/architecture-contract.md` before intake, outlining, and
handoff. It supplements the section catalogue with required traceability,
baseline/target/gap analysis, compatibility rules, verification obligations,
and upstream reconciliation. Tailor the depth, not the truthfulness.

Read the following reference files as needed during the workflow:

| Reference             | When to read                                                   | Path                              |
| --------------------- | -------------------------------------------------------------- | --------------------------------- |
| **Document anatomy**  | Before outlining — structural patterns and section catalogue   | `references/document-anatomy.md`  |
| **Research protocol** | Before the research phase — methodology and source evaluation  | `references/research-protocol.md` |
| **Editing checklist** | Before the final editing pass — the fluff-elimination protocol | `references/editing-checklist.md` |

## Governing principles

1. **Evidence before assertion.** Every architectural claim, technology
   choice, or design trade-off must cite a source, benchmark, or reasoned
   argument. Unsupported claims get cut in editing.

2. **Precision over comprehensiveness.** A shorter document that says
   exactly what it means beats a longer one that covers everything vaguely. The
   editing pass exists to enforce this.

3. **External artefacts first.** Schemata, domain models, interface
   contracts, and code snippets are drafted as separate files, validated
   independently, then incorporated into the document. This prevents drift
   between prose descriptions and actual definitions.

4. **Diagrams earn their place.** Every Mermaid diagram must be
   validated with nixie before incorporation. A diagram that does not parse is
   worse than no diagram.

5. **The document is the design.** Ambiguity in the document is
   ambiguity in the design. If a section cannot be written clearly, the design
   is not yet clear enough.

6. **Verification is a design decision.** What must be true for the
   system to be correct? The answer is not "it passes its tests" — tests verify
   only what you thought to check. Name the invariants, state the verification
   method, and identify what the test suite cannot catch. Unit and behavioural
   tests are implementation defaults; they do not belong in a design document
   unless the architecture makes a specific testability choice worth recording.
   Formal correctness properties, property-based provers, model-checked
   invariants, and combinatorial interaction surfaces are design-level
   decisions and must be treated as such.

7. **General anti-cosplay rule.** For each proposed obligation, name the
   decision it informs, failure it prevents or detects, property it
   establishes, or external requirement it satisfies. Choose the least
   burdensome effective mechanism for the project's actual participants and
   practices. Never invent roles, approvals, commercial targets, or gates to
   imitate another project. Preserve explicit requirements and engineering
   rigour. Omit ceremony without requiring an exemption record.

## Contract with upstream and execution skills

The terms of reference owns problem-space intent; this skill owns the design
and its verification obligations. The roadmap sequences work, and `execplans`
turns an approved slice into a self-contained execution contract. Do not copy
its entire template into a design or treat design acceptance as implementation
approval. Read the installed `execplans` skill and its template when preparing
that handoff; record the version inspected or state that it is unavailable.

Use selective stable IDs and a revision-pinned `Conformance basis`. Preserve
links from upstream goals, constraints, success criteria, and assumptions to
requirements, design elements, gaps, and verification obligations. Changes
require impact analysis in both directions. A passing check demonstrates only
the property and scope it actually exercises; it does not approve a design.

Designs MUST NOT prescribe source-API compatibility machinery for private APIs
(including application-internal public surfaces), test-only APIs, pre-1.0 APIs,
or unreleased API changes ahead of the latest formal release tag. Change the
interface and all affected callers together. A plateau requires a coherent
validated state, not parallel old and new interfaces. Assess existing released
1.0+ contracts and deployed-data or wire-format obligations separately. An
inherited compatibility demand in a prohibited case is a conflict to resolve
explicitly, not permission to add a wrapper.

## Workflow

Execute these phases in order. Each phase produces concrete output before the
next begins. Do not collapse phases or draft prose before the outline is agreed.

### Phase 0 — Intake and scoping

First read `docs/terms-of-reference.md`, `docs/context.md`, governing ADRs,
existing designs, relevant ExecPlans, and the roadmap when present. Record
exact revisions and distinguish accepted decisions from draft proposals and
observed implementation. Missing upstream material stays explicit; do not
invent it. Use sync/work summaries to find evidence, not to certify state.

Establish the document's boundaries:

1. **Problem statement.** What is being designed, and why? If the user
   has provided a brief or prompt (as in the splitters example), extract the
   authoritative problem statement from it. If not, draft one and confirm.

2. **Audience.** Who will read this document? Developers implementing
   the system, reviewers evaluating the design, operators running it, or a
   combination? Pitch depth and vocabulary accordingly.

3. **Scope boundaries.** What is explicitly in scope? What is an
   explicit non-goal? Non-goals prevent scope creep during drafting.

4. **Decision authority.** Which design choices does this document make
   versus defer? Identify decisions that belong in separate ADRs, roadmaps, or
   engineering standards documents.

5. **Prior art.** Does the user have existing documents, codebases, or
   designs that inform this one? Identify them early — they set constraints.

6. **Verification scope.** What must be demonstrably true for the
   design to be considered correctly implemented? Are there formal correctness
   properties the system must satisfy — protocol invariants, state-machine
   safety conditions, consistency guarantees? Does the feature surface carry
   significant combinatorial interaction space (flags, modes, integrations)
   that requires an explicit coverage strategy? If neither question produces an
   answer, note that — it is itself a design decision.

7. **Baseline and obligations.** Establish the current implementation and
   applicable release/deployment baselines, stakeholder concerns, governing
   principles, inherited constraints, and real compatibility commitments.
   Identify evidence that will expire on an upstream change or rebase.

If the user's prompt already answers these questions (as a detailed brief
would), extract and confirm rather than re-asking.

### Phase 1 — Research

Conduct targeted research using available tools. The goal is to ground the
design in current ecosystem reality, not to produce a literature review.

**Use Firecrawl MCP when available.** A companion Firecrawl skill provides tool
surface details and query patterns — load it for the research phase. → Read
`references/research-protocol.md` for research methodology and source
evaluation criteria.

**When Firecrawl MCP is not connected,** fall back to `web_search` and
`web_fetch` for research. The research protocol still applies.

Research targets (select those relevant to the design):

- **Existing solutions and prior art.** Follow up the terms of reference's
  findings or investigate directly if none exist. Compare relevant mechanisms
  in current tools, adjacent domains, and abandoned approaches. Which
  trade-offs explain their results? What should the design reuse, adapt, avoid,
  or test? Where independent implementation serves a learning goal, explain
  what the comparison can teach. Assess competitors when competition affects
  the choice.
- **Standards and specifications.** Are there relevant RFCs, W3C specs,
  protocol definitions, or de facto standards?
- **Academic and industry literature.** Are there research results,
  benchmarks, or well-known architectural patterns that inform the design?
- **Technology baseline.** For implementation choices (languages,
  frameworks, infrastructure), gather current version numbers, API surfaces,
  and known constraints.

For each disputed design choice, identify the claim that would change the
decision. Use the Research Index for published results and the Developer Index
for implementation experience where available. Check both against the target
workload. Carry any material mismatch into the research summary as a risk or a
proposed experiment with a measurable outcome.

Produce a research summary as a working note. This is not part of the final
document, but it informs every subsequent phase. Include sources with URLs.
Preserve decision-relevant measurements, source revisions, and limitations in
durable referenced artefacts; do not discard the only evidence when removing
the working note. Record unexecuted checks as planned, not passed.

### Phase 2 — Outline

Produce a section-level outline of the document. → Read
`references/document-anatomy.md` for the section catalogue and structural
patterns.

The outline must:

- map each applicable upstream requirement to a stable design requirement,
  design element, and verification obligation, or an explicit unresolved gap,
- distinguish baseline, target, and retained/changed/added/removed elements;
  assign actionable gaps and dispositions without manufacturing roadmap work,
- identify stakeholder concerns that need a view, then choose the smallest
  useful representation rather than defaulting to diagrams,
- identify sections that need external artefacts (schemata, models,
  code, interface definitions),
- flag sections where research gaps remain,
- establish the dependency order between sections (some sections
  reference concepts defined in earlier ones),
- identify verification targets: named invariants, formal properties,
  and combinatorial interaction surfaces that require explicit design decisions
  rather than deferred implementation choices,
- include the compact contract records in `references/architecture-contract.md`:
  conformance basis, concerns/views, gap register, verification obligations,
  compatibility assessment, and handoff/readiness. Combine sections when the
  scope is small; state why an inapplicable record is unnecessary.

Present the outline to the user for agreement before proceeding. The outline is
a contract — deviations during drafting require justification.

### Phase 3 — External artefacts

Before drafting prose, produce the structured artefacts that the document will
reference. Draft each as a separate file in the working directory.

Artefact types and their file formats:

| Artefact                | Format                                                     | Purpose                                       |
| ----------------------- | ---------------------------------------------------------- | --------------------------------------------- |
| Domain model / glossary | Markdown or TOML                                           | Normative terminology and entity definitions  |
| Data schemata           | SQL, Protobuf, JSON Schema, TOML, or language-native types | Canonical data structures                     |
| Interface contracts     | OpenAPI, gRPC `.proto`, CLI help text, or type signatures  | API and command surfaces                      |
| Configuration formats   | TOML, YAML, or JSON with comments                          | On-disk or runtime configuration shapes       |
| Code snippets           | Language-native source files                               | Reference implementations, algorithm sketches |
| State machines          | Mermaid `stateDiagram-v2`                                  | Lifecycle and transition definitions          |
| Sequence diagrams       | Mermaid `sequenceDiagram`                                  | Interaction protocols                         |
| Architecture diagrams   | Mermaid `graph` or `C4Context`                             | System structure                              |
| Entity relationships    | Mermaid `erDiagram`                                        | Data model relationships                      |

**Why external files?** Three reasons:

1. **Validation.** Code compiles or it doesn't. Schemata parse or they
   don't. Catching errors before they enter prose prevents a class of document
   bugs.
2. **Reconciliation.** When a schema changes, updating one file and
   re-incorporating is less error-prone than hunting through prose.
3. **Reuse.** External artefacts can seed implementation directly.

For Mermaid diagrams, validate each one immediately after drafting:

```bash
# Clone nixie if not already present
git clone https://github.com/leynos/nixie.git /tmp/nixie 2>/dev/null || true

# Inspect nixie's README for current invocation instructions
cat /tmp/nixie/README.md

# nixie validates inline Mermaid blocks in Markdown files.
# Wrap standalone .mmd files in a Markdown fenced block before
# passing them to nixie:
validate_mermaid() {
  local src="$1"
  local tmp
  tmp=$(mktemp --suffix=.md)
  printf '```mermaid\n' > "$tmp"
  cat "$src" >> "$tmp"
  printf '\n```\n' >> "$tmp"
  # Run nixie against the wrapper file — consult the README output
  # above for the exact invocation command.
  cd /tmp/nixie && <nixie-command> "$tmp"
  local rc=$?
  rm -f "$tmp"
  return $rc
}
```

On first use in a session, read nixie's README to confirm the invocation
command — the tool may evolve. The wrapper function above handles the common
case of validating a standalone `.mmd` file by embedding it in a Markdown
document, which is nixie's expected input format.

If a diagram does not validate, fix it before proceeding. Do not defer diagram
fixes to the editing pass.

### Phase 4 — Drafting

Draft the document section by section, following the agreed outline. For each
major component, record the requirements it satisfies, reused assets and their
contracts, and the rationale for custom implementation. Discover existing
principles and express their statement, rationale, and implications; do not
invent principles or mistake preferences for hard constraints.

Design implementation and verification together. Name invariants, intermediate
lemmas, external axioms, methods, bounds, and residual gaps. Include a
non-vacuity argument and real-boundary coverage where repository-owned logic
relies on an external contract. Keep exact execution commands in the ExecPlan,
while preserving the design-level discharge criteria here. See
`references/architecture-contract.md` for the obligation record and method
selection rules.

**Drafting rules:**

1. **One section at a time.** Complete each section before starting the
   next. This prevents half-finished sections from accumulating.

2. **Incorporate artefacts by reference or inline.** When a section
   references an external artefact, either include it as a fenced code block
   (for short artefacts) or reference the file path (for long ones that will be
   adjacent to the design doc in the repository).

3. **Diagrams are prose, not decoration.** Every diagram must be
   introduced by a sentence explaining what it shows and followed by prose that
   draws attention to the important relationships. A diagram without
   surrounding prose is a diagram the reader will skip.

4. **Cross-reference, don't repeat.** If a concept is defined in
   section 3, section 7 should reference it, not redefine it. Forward
   references are acceptable if flagged ("see §7.2 below").

5. **Decision records.** When the design makes a non-obvious choice,
   record the decision, the alternatives considered, and the reasoning. These
   can be inline or referenced as separate ADR files, depending on the
   document's conventions.

6. **Failure modes are not optional.** Every system has failure modes.
   If a section describes a mechanism, it should also describe what happens
   when that mechanism fails, degrades, or receives unexpected input.

7. **Write in active voice.** "The orchestrator dispatches tasks" not
   "Tasks are dispatched by the orchestrator." Passive voice obscures agency
   and responsibility — both of which matter in a design.

**Section-level checklist (apply to each section before moving on):**

- Does this section fulfil its obligation from the outline?
- Are all claims substantiated?
- Are all artefacts incorporated or referenced?
- Would removing any paragraph lose information? If not, remove it.
- Does the section introduce terms that should be in the glossary?

### Phase 5 — Diagram validation pass

After all sections are drafted, run every Mermaid diagram through nixie as a
batch. If the design document is a single Markdown file with inline Mermaid
blocks, pass the entire file to nixie directly — this is its native input
format.

```bash
cd /tmp/nixie && <nixie-command> /path/to/design-document.md
```

Fix any failures. This is a hard gate — a document with broken diagrams is not
complete.

### Phase 6 — Editing pass

The editing pass is mandatory, not optional. Its purpose is to remove fluff,
tighten prose, and enforce consistency.

→ Read `references/editing-checklist.md` for the complete protocol.

**The editing pass is destructive.** It removes content. It shortens sentences.
It eliminates hedging, throat-clearing, and unsupported claims. This is
intentional. A design document that says less but means it is more useful than
one that says more and hedges.

The editing pass addresses these categories in order:

1. **Structural coherence.** Do sections flow logically? Are there gaps
   or redundancies? Does the document fulfil the outline contract?

2. **Fluff elimination.** Delete every sentence that does not
   contribute information. Delete every word that does not contribute meaning.
   Specific targets:
   - Throat-clearing ("It is worth noting that…", "In order to…")
   - Hedge words ("perhaps", "it seems", "arguably", "it could be said")
   - Tautologies ("completely unique", "very essential")
   - Filler transitions ("Additionally", "Furthermore", "Moreover" when
     the connection is already obvious)
   - Meta-commentary about the document itself ("This section
     describes…", "As mentioned above…")

3. **Vocabulary precision.** Replace vague terms with precise ones.
   "The system handles errors" → "The dispatcher retries failed tasks three
   times with exponential backoff." Specificity is the difference between a
   design and a wish list.

4. **Consistency.** Terminology, capitalisation, hyphenation, and
   spelling must be consistent throughout. If the glossary says "merge base"
   (two words), every instance in the document must match.

5. **Source verification.** Every factual claim must still have a
   source. Any claim that lost its source during drafting either gets one or
   gets cut. Re-check stale symbols, baselines, assumptions, blocker edges, and
   evidence scope. Preserve explicit uncertainty; editing must not turn a
   proposal, bounded check, or missing result into a fact.

6. **Locale enforcement.** British English with Oxford spelling
   throughout (unless the user specifies otherwise): -ize, -yse, -our, -re,
   -ll-, spaced en dash, Oxford comma, sentence case headings.

### Phase 7 — Assembly and delivery

Assemble the final document:

1. Incorporate all validated external artefacts.
2. Add front matter (title, status, audience, date).
3. Add a table of contents if the document exceeds ~30 sections.
4. Add a glossary if domain-specific terms are used.
5. Add a references section with all cited sources.
6. Reconcile the contract records, diagrams, external artefacts, and
   upstream revisions. Hand off the selected requirement/gap IDs, target
   states, obligations, external assumptions, compatibility classification,
   acceptance boundaries, and unresolved decisions to `execplans`.
7. State readiness and approval separately. The receiving plan maps these
   inputs to `Conformance basis`, `Verification plan`, milestones, and
   acceptance evidence without inventing approvals or past results.
8. Deliver as a Markdown file. Record what remains designed, implemented,
   verified, released, or deployed; do not collapse these states.

If the user requests a Word document (.docx), use the docx skill for final
formatting after the Markdown master is complete.

## Structural patterns across df12 design documents

These patterns are observed in the example corpus (Corbusier, Episodic, Weaver,
Zamburak, Splitters) and should inform — not rigidly constrain — the outline:

- **Zamburak pattern.** Threat model → trust boundaries → architecture
  → component contracts → verification. Suited to security-critical systems.
  Normative glossary up front. Explicit non-goals. Companion documents
  referenced by path.

- **Episodic pattern.** Overview → goals/non-goals → personas →
  architectural summary → component responsibilities → agent graph architecture
  → data model → operations. Suited to data-pipeline and orchestration systems.
  ADRs referenced. Mermaid-heavy.

- **Weaver pattern.** Vision → comparative analysis → architecture →
  component deep-dive → security model → agent capabilities → roadmap. Suited
  to developer tools. Extensive ecosystem survey. Academic references.

- **Corbusier pattern.** Executive summary → system overview → detailed
  architecture → component specifications → data model → operations →
  appendices with glossary and acronyms. Suited to platform products. Tables
  for stakeholder mapping. Mermaid for component topology.

Choose the pattern that best fits the system being designed, or hybridize where
appropriate. The outline phase is when this decision is made.

## Tool integration notes

### Firecrawl MCP

A companion Firecrawl skill provides the tool surface, query patterns, and
usage guidance for the Firecrawl MCP server. Load it alongside this skill when
conducting the research phase.

Firecrawl is the preferred research tool for crawling documentation sites,
extracting structured content from JavaScript-rendered pages, and scraping
specification documents. When Firecrawl MCP is not connected, degrade to
`web_search` and `web_fetch` and note the degradation in the research summary.

### nixie (Mermaid validation)

nixie (`github.com/leynos/nixie`) validates inline Mermaid diagrams in Markdown
files. Its native input is a Markdown document containing fenced Mermaid code
blocks — it extracts and validates each one.

Use it at two points:

1. After drafting each diagram (Phase 3) — wrap standalone `.mmd`
   files in a Markdown code fence before passing to nixie.
2. As a batch validation of the complete document (Phase 5) — pass
   the assembled Markdown file directly.

Clone nixie into `/tmp/nixie` on first use. Read its README to confirm the
invocation command before calling it — the tool may have changed since this
skill was written.

### df12 copy skill

If producing a design document for a df12 Productions product, also load the
`df12-copy` skill for voice and style enforcement. The editing pass (Phase 6)
should then apply both the editing checklist from this skill and the self-check
from `df12-copy`.

## Failure modes

- **Research phase produces no useful results.** Acknowledge the gap
  explicitly in the document. Do not fabricate ecosystem context.
- **Diagram fails nixie validation.** Fix the diagram. Do not skip
  validation. If the diagram cannot be fixed, replace it with a structured
  prose description and note the limitation.
- **Outline disagreement.** If the user disputes the outline, resolve
  before drafting. Drafting against a contested outline wastes effort.
- **Scope creep during drafting.** If a section grows beyond its
  outline allocation, either the outline was wrong (update it) or the section
  contains fluff (edit it). Do not silently expand scope.
- **External artefact contradicts prose.** An approved canonical schema
  governs its definitions, not the whole project's intent. Compare both
  artefacts with the accepted upstream requirement. Correct transcription
  drift; otherwise record a proposed deviation and its impacts. Do not rewrite
  requirements to legitimize a generated artefact or current code.
- **Implementation falsifies the design.** Reopen the affected claim and
  requirement/gap links. An executing ExecPlan records the deviation in
  `Decision log`, enters `BLOCKED`, and awaits explicit acceptance. Update the
  ToR, design, or ADR with the approved resolution before `COMPLETE`;
  mechanical changes that alter neither intent nor architecture stay in the
  execution log.

## Anti-patterns to avoid

- **The literature review.** A design document is not a survey paper.
  Keep findings that inform a choice, expose a risk, or motivate an experiment.
  Cut unrelated survey material.
- **The feature catalogue.** Listing what the system does without
  explaining how, why, or what happens when it fails is a product brief, not a
  design document.
- **The aspirational roadmap.** "In future, the system could…" belongs
  in a roadmap document, not in a design specification. The design document
  describes what is being built, not what might be built later.
- **The diagram gallery.** Diagrams without surrounding prose are
  decoration. Every diagram needs introduction, explanation, and connection to
  the narrative.
- **The hedge forest.** "This could potentially perhaps be implemented
  using…" — if the design has not decided, say so explicitly rather than
  hedging. Indecision is information; hedging is noise.
- **The test list.** "Unit, integration, and end-to-end tests will be
  written" is not a testing strategy — it is what every software project does
  by default. A design document that lists test types without recording a
  non-obvious verification decision is wasting words. Cut it, or replace it
  with the actual design choice.
- **Vague correctness.** "The system must be reliable", "data must not
  be lost", "the API must be correct" are aspirations, not verifiable
  properties. A design that cannot state what correct means in precise,
  observable terms has not finished designing. Every correctness claim must
  name the mechanism that enforces or demonstrates it.
- **The ignored combination space.** A system with N feature flags,
  operating modes, or integration targets has a combination surface that does
  not verify itself. Leaving it unaddressed in the design is not an omission —
  it is a choice to carry that risk silently. Name the surface, state the
  coverage strategy, and take responsibility for the gaps.
