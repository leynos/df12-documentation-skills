---
name: terms-of-reference-doc
description: Create terms of reference defining the problem space, users, scope, constraints, and open questions before design.
---

# Terms of reference document generation

A skill for producing rigorous terms of reference documents that capture the
problem space before any solution work begins.

The terms of reference is the upstream artefact in the df12 documentation
suite. The tech design document expands on the *how*; the roadmap sequences the
*when*; the terms of reference settles the *why*, *for whom*, and *bounded by
what*. Without it, design choices float free of the problem they are meant to
solve, and roadmaps prioritise work whose value cannot be defended.

## Before starting

Read `references/problem-contract.md` before intake and again at handoff. It
defines the problem-space contract, compatibility exclusions, evidence
freshness, and change feedback that complement the workflow below. Apply its
risk-based tailoring: no mandatory enterprise domains or ceremonial sections.

Read the following reference files as needed during the workflow:

- **Elicitation protocol**:
  `references/elicitation-protocol.md`. Read before Phase 2 for interview
  discipline, question patterns and exit conditions.
- **Editing checklist**:
  `../tech-design-doc/references/editing-checklist.md`. Read before Phase 4 for
  the fluff-elimination protocol shared with `tech-design-doc`.
- **Document anatomy**:
  `../tech-design-doc/references/document-anatomy.md`. Read optionally as a
  cross-reference for the section catalogue used by `tech-design-doc`.

## Governing principles

1. **Problem space, not solution space.** A terms of reference describes
   what is true about the world the product enters: who the users are, what
   they are trying to accomplish, what constrains the work. It does not choose
   technologies, draw architectures, or sequence implementation. Record an
   already imposed platform or technology as a sourced constraint, not as a new
   design decision. Solution candidates belong in the tech design handoff, not
   in the terms of reference.

2. **Elicit, don't infer.** The domain knowledge lives in the user's
   head and in their existing artefacts. The skill's job is to extract it,
   challenge it, and persist it — not to manufacture it from plausible-sounding
   generalities. When the user does not know an answer, the skill records that
   as an open question rather than inventing one.

3. **Goals and non-goals carry equal weight.** A terms of reference
   without explicit non-goals is a wish list. Scope insurance comes from naming
   what the product will deliberately *not* do.

4. **Distinguish known, assumed, and open.** Every claim in the
   document inherits one of three statuses: established from evidence, assumed
   pending verification, or unresolved. Conflating these produces false
   confidence.

5. **Save progress; allow exit.** Elicitation is iterative. The skill
   writes the document as it goes, not only at the end. The user can declare
   "good enough" and ship a v0.1 terms of reference with open questions marked
   — that is the correct outcome when further elicitation has diminishing
   returns.

6. **The document is living.** A terms of reference is updated when
   reality changes: a new user segment appears, a constraint lifts, a non-goal
   becomes a goal. The skill produces v1; subsequent revisions are expected and
   welcome.

7. **General anti-cosplay rule.** For each proposed obligation, name the
   decision it informs, failure it prevents or detects, property it
   establishes, or external requirement it satisfies. Choose the least
   burdensome effective mechanism for the project's actual participants and
   practices. Never invent roles, approvals, commercial targets, or gates to
   imitate another project. Preserve explicit requirements and engineering
   rigour. Omit ceremony without requiring an exemption record.

## Contract with downstream skills

Give each goal a stable ID. Use IDs selectively for hard constraints,
success criteria, important assumptions, and open questions. Preserve existing
IDs across revisions without silently changing their meaning. Record source
revision, evidence status, decision owner, and affected downstream items as
applicable. `[KNOWN]` means supported within its stated scope. It implies
neither approval nor immutability.

A completed draft does not authorize implementation. Hand off approved intent
and unresolved decisions separately. `tech-design-doc` owns design choices;
`roadmap-doc` owns sequencing; `execplans` owns execution tolerances,
`Conformance basis`, `Verification plan`, and milestone acceptance. Do not
invent downstream milestone IDs, approvals, owners, or evidence.

Terms of reference MUST NOT create source-API compatibility requirements for
private APIs (including application-internal public surfaces), test-only APIs,
pre-1.0 APIs, or unreleased API changes ahead of the latest formal release tag.
Update those interfaces and their callers together. Existing released 1.0+
contracts and deployed-data or wire-format obligations require separate,
sourced assessment; an internal change does not erase a released contract. If
an inherited document conflicts with these exclusions, record the conflict for
explicit resolution. Do not authorize a shim or silently rewrite history.

## Workflow

Execute these phases in order. Each phase produces concrete output before the
next begins. Do not collapse phases — particularly, do not draft prose before
the provisional sketch is agreed.

### Phase 0 — Intake and prior art discovery

The first instinct is to grill. Resist it. Find what already exists first; the
user has often answered half the questions already, and re-asking signals that
the skill has not read its inputs.

Check these locations and read what is present:

- Files attached to the prompt.
- `README.md` and any `docs/README.md` in the repository root.
- `docs/terms-of-reference.md` (prior versions; the skill may be
  updating rather than creating).
- `docs/context.md` (ubiquitous language; defines terms the user
  already considers settled).
- `docs/adrs/`, `docs/decisions/`, or a legacy `docs/adr/` (architectural
  decisions reveal constraints and prior reasoning). Read every one that exists.
- `docs/design.md`, `docs/architecture.md`, or any tech design
  documents.
- `docs/roadmap.md`.
- Relevant ExecPlans, release tags, merged/open PRs, and acceptance evidence.
  Use sync and daily summaries as discovery aids; verify their underlying
  records before carrying forward a status or blocker. See the evidence and
  dependency rules in `references/problem-contract.md`.
- Any pitch decks, briefs, or proposals the user references.

**A note on order.** If a tech design document or roadmap exists but no terms
of reference, the skill is being asked to write upstream documentation
downstream. This is a smell worth surfacing: the design may be solving a
problem that has not been articulated, or the team may have implicit
assumptions worth making explicit. Acknowledge the ordering, then proceed —
reconstructing the terms of reference from existing solution-space artefacts is
a legitimate exercise. Separate observed behaviour from approved intent;
existing code is not proof that its requirements were ever accepted. Record
mismatches as design gaps instead of retrofitting goals to justify the code.

Look beyond the supplied material for relevant prior art (§3). Follow leads
from existing research and check primary sources where available. Record source
links and limits of the search. A sparse search result cannot establish novelty.

For an unfamiliar problem, search for the outcome people need and the
workarounds they use. Try a second description from an adjacent field. When
available, load `firecrawl-mcp` and choose sources to fit the question.

- Use the Research Index to find studies of the problem. Follow references
  back to original evidence and citations forward to later evaluations. Check
  the population, setting, and outcome in the paper itself.
- Use the Developer Index to find comparable tools and reports of failed
  attempts. Open the original issue or release to check what happened.
- Use Alexandria for a specific provider record, such as a published usage
  statistic. Check its date and scope. Obtain user approval before exceeding 10
  credits per Alexandria search or proceeding with an unbounded cost.

Use primary publications and project records directly if an index is
unavailable. Stop searching when a second reworded query returns the same
evidence, and record what stayed unanswered. Keep private details out of
external queries. Record what each source shows, whose experience it covers,
and what remains to ask. A complaint in another project can motivate an
interview question. Only evidence about the intended users can establish that
they share the problem.

Produce a working note that catalogues:

- What artefacts exist.
- Which sections of the terms of reference each artefact informs.
- Where artefacts conflict (these become elicitation targets).
- What is conspicuously absent (also elicitation targets).

### Phase 1 — Provisional sketch and gap analysis

Build a section-level sketch of the terms of reference from the prior art
alone. For every section, mark each claim with one of three tags:

- `[KNOWN]` — established from an explicit source in the prior art, within
  the scope that source supports. A brief or request establishes what the
  sponsor asks for, not the truth of an empirical claim inside it; that claim
  needs its own evidence.
- `[ASSUMED]` — the prior art implies it but does not state it; or it
  is a reasonable inference that needs confirmation.
- `[OPEN]` — no answer in the prior art.

Example:

```markdown
## 4. Users and stakeholders

### Primary user
[KNOWN] Solo developers and small teams shipping CLI tools.
Source: README.md, intro paragraph.

[ASSUMED] Predominantly Rust and Python developers.
Source: inferred from example projects in /examples.

[OPEN] Whether enterprise developers in regulated environments are in
or out of scope.
```

Present the sketch to the user before proceeding. Confirm `[KNOWN]`, challenge
`[ASSUMED]`, agree the priority order for resolving `[OPEN]`.

This phase exists specifically to prevent the failure mode the Grill With Docs
skill was built to address: the agent re-asking questions whose answers already
sit in `docs/context.md` or the README. The user should never have to repeat
themselves.

### Phase 2 — Elicitation

→ Read `references/elicitation-protocol.md` for question patterns,
single-question discipline, dependency ordering, and exit conditions. Also use
the concern, scenario, authority, and dependency probes in
`references/problem-contract.md`. Ask only for information the sources do not
already settle. An assumption remains an assumption without evidence, even when
its failure consequence is unknown or immaterial.

The elicitation phase resolves `[ASSUMED]` and `[OPEN]` items in dependency
order. The most important rules:

1. **One question at a time.** Asking three questions at once produces
   one answered question and two forgotten ones, or a torrent of prose that
   conflates the answers.
2. **Walk dependencies, not sections.** "What is the primary user?"
   gates "what job are they doing?" gates "what is success?" — answer in that
   order, even if it crosses section boundaries.
3. **Challenge fuzzy language.** When the user says "developers", ask
   which kind. When they say "enterprises", ask which size, sector, maturity.
   Fuzziness in the terms of reference becomes ambiguity in the design.
4. **Surface tensions.** If the user's current answer contradicts an
   earlier one, name the contradiction and ask which is authoritative. Do not
   silently resolve it.
5. **Persist as you go.** Write to `docs/terms-of-reference.md` after
   each substantive resolution, not at the end. The user can read the evolving
   document and catch drift.
6. **Accept exits gracefully.** When the user says "good enough, let's
   ship this with open questions noted", do it. Mark the remaining items in the
   Open Questions section and proceed to drafting.

### Phase 3 — Drafting

By Phase 3, the document is mostly written. Drafting consolidates, fills gaps,
and writes the connective tissue between resolved items.

The output document follows the structure in the next section. While drafting:

- **Cross-reference `docs/context.md`** for every domain term. If the
  terms of reference introduces a term not in `context.md`, propose it as an
  addition.
- **Flag ADR candidates.** Decisions surfaced during elicitation that
  are hard to reverse — choice of regulatory framework, primary user segment,
  business model — warrant ADRs. Note them in the handoff section.
- **Separate goals, measures, and ideas.** A goal might be to help new users
  reach their first useful result sooner. A possible success criterion is a
  median time below five minutes under stated conditions. Whether automatic
  configuration achieves that reduction is an idea for the roadmap. Keep the
  goal even if that approach fails.
- **Phrase non-goals as positives.** "We are not building X" is fine,
  but "X is out of scope; users seeking X should use Y" is more useful and
  prevents the non-goal from being relitigated.

### Phase 4 — Editing pass

→ Read `../tech-design-doc/references/editing-checklist.md` for the complete
protocol.

The editing pass is mandatory. Apply all seven passes from the checklist
(structural coherence, fluff elimination, vocabulary precision, consistency,
source verification, locale enforcement, final read).

Terms-of-reference-specific targets for the editing pass:

- **Contract reconciliation.** Check trace IDs, source revisions, stakeholder
  concerns, approval state, compatibility exclusions, and dependency unblock
  conditions against `references/problem-contract.md`. Preserve explicit
  uncertainty and evidence limits during prose editing.
- **Aspirational language.** "We aim to delight users" is not a goal;
  it is mood music. Cut or replace with a verifiable outcome.
- **Persona zoo.** A document with seven personas usually has two real
  ones and five composites. Consolidate.
- **Stealth solutions.** Phrases like "the system will use" or "the
  database stores" smuggle solution-space decisions into the problem statement.
  Move them to the design document or cut.
- **Job-to-be-done as feature list.** "The user wants to filter the
  dashboard" is a feature, not a job. The job is the situation the user is in
  and the outcome they need. Rewrite.
- **Vague success criteria.** "Users will be satisfied" is not
  measurable. Either name the signal that indicates success, or acknowledge
  that the criterion is currently unmeasurable and record it as an open
  question.

### Phase 5 — Handoff and companion artefacts

A finished terms of reference is the start of a chain, not the end. Before
delivering, identify what comes next:

1. **Context.md additions.** Every domain term used in the terms of
   reference that is not already in `docs/context.md` should be a candidate
   addition. Produce a patch or a list of proposed entries.
2. **ADR candidates.** Hard-to-reverse decisions surfaced during
   elicitation become ADRs. Name them; do not write them in this skill.
3. **Open questions register.** The Open Questions section lists what
   remains unresolved, with criteria for resolution and an owner where
   possible. This is the primary input to the next iteration.
4. **Downstream readiness.** Note whether the terms of reference is
   complete enough to begin a tech design (`tech-design-doc`) or roadmap
   (`roadmap-doc`). It usually is, with open questions acknowledged; it
   occasionally is not, and the user should know that before downstream work
   begins.
5. **Traceable handoff.** Supply the revision, approval state, stable IDs,
   stakeholder concerns, success measures, and scoped dependency conditions
   that the design and ExecPlan will inherit. Distinguish ready-for-design,
   bounded-discovery-only, and blocked work; name what each open item gates.
6. **Feedback route.** Name the upstream sections and decision authority to
   revisit if implementation falsifies an assumption. Record proposed changes
   without presenting them as accepted. Reconcile affected design, roadmap, and
   ExecPlan links before claiming the change complete.

Deliver the document to `docs/terms-of-reference.md` unless the user specifies
otherwise.

## Document structure

The output `docs/terms-of-reference.md` follows this structure. Section
ordering reflects dependency: later sections may refer to earlier ones, not the
reverse.

### Front matter

- **Title.** Project or product name followed by "— terms of reference".
- **Status.** Draft, v0.1, accepted, superseded.
- **Audience.** Who is expected to read this. For a terms of reference,
  the audience usually includes product owners, engineering leads, design, and
  any external sponsor.
- **Companion documents.** Pointers to `context.md`, `docs/design.md`,
  `docs/roadmap.md`, relevant ADRs.
- **Date and version.** Last substantive revision.
- **Authority and evidence basis.** Owner/approver if known, approval evidence,
  source revisions, and last verification date. Keep document acceptance
  separate from product delivery status.

### 1. Background and motivation

What prompted the work? Explain any material change in circumstances. Learning,
experimentation, personal utility, enjoyment, and public benefit can each
justify a project. For an experiment, state what the investigator wants to
discover, even if an existing tool already solves the practical job.

### 2. Domain

The territory the product operates in. Cover:

- The field of practice (e.g. observability, compliance reporting,
  audio production).
- Established conventions, norms, and assumptions in that field.
- Prior art the product builds on, displaces, or coexists with.
- Regulatory or contractual bedrock that shapes what is even possible.

Cross-reference `docs/context.md` for terminology. If `context.md` does not yet
exist, this section is where the first cut of domain vocabulary appears — but
flag it for promotion to `context.md`.

### 3. Existing solutions and prior art

Maintain an external focus regardless of commercial intent. Investigate the
most relevant examples and explain what they teach about the problem.

- How do people handle the job today, including workarounds or doing nothing?
- Which tools, libraries, services, or adjacent fields face similar problems?
- What do research, standards, discontinued efforts, and experience reports
  reveal about previous successes, failures, and assumptions worth testing?
- Where competition matters to the project, which alternatives do users weigh
  and what differences affect their choice?

Explain what remains worth doing or learning. Identify opportunities to reuse,
contribute, collaborate, or explore independently. Pass promising mechanisms
and unanswered technical questions to the design without prescribing a choice.

### 4. Users and stakeholders

Identify the people involved. For each user type:

- A descriptive name (not a marketing persona name).
- Their context: role, working environment, technical fluency.
- What they care about.
- What they will ignore or actively dislike.
- Their current alternative for the job-to-be-done.

Distinguish:

- **Primary users.** The product is built for them.
- **Secondary users.** They interact with the product but it is not
  built for them (e.g. reviewers of artefacts the primary user produces).
- **Stakeholders.** They influence or fund the work without using the
  product directly.
- **Non-users.** People the product is explicitly not for. Naming them
  prevents scope drift.

Use a table when it clarifies distinct concerns or decision rights. For a
single maintainer, a sentence may suffice. Include each material concern, the
question for the design, the evidence needed, and who can decide. Do not assume
that the person funding the work can approve every risk.

### 5. Job to be done

For each primary user, state the job in the canonical form:

> When *[situation]*, *[user type]* wants to *[motivation]*, so they
> can *[outcome]*.

Avoid feature-shaped jobs ("the user wants to export CSV"). A genuine
job-to-be-done is the situation and the outcome; the feature is the solution.
Multiple features can serve one job; one feature can serve multiple jobs.

Where relevant, name:

- The functional dimension (what is accomplished).
- The emotional dimension (how the user wants to feel).
- The social dimension (how the user wants to be seen).
- The competing alternatives currently used, including
  workarounds and "do nothing".

For multi-actor or integration-heavy work, add a small problem-space scenario:
trigger, actors, preconditions, normal and exceptional flows, observable
outcome, and measure. Use it to test the job statement, not to prescribe an
implementation. Omit it when it adds no decision-relevant information.

### 6. Scope

Two subsections, with defensible boundaries rather than matching lengths:

#### 6.1 Goals

The ToR must define the Goals in GIST (Goals, Ideas, Steps, Tasks). Give
each goal a stable project-local ID and describe a verifiable outcome for
the people affected or a question the project aims to answer. In §7, link
each goal to observable success criteria or identify the unresolved measure.
If intent remains unclear, record an open question and keep the draft
provisional. Never invent a goal to justify scheduled work.

#### 6.2 Non-goals

Explicit exclusions. Each non-goal should be plausible enough that a reasonable
reader might have expected it to be in scope; recording non-goals that nobody
would have expected is busywork.

Where useful, pair non-goals with a redirect: "X is out of scope; users needing
X should use Y."

### 7. Success criteria

Which signals reflect the project's actual goals? Select those that apply:

- **User-facing success.** Signals from users — adoption, retention,
  task completion, satisfaction — that indicate the job is being done.
- **Operational success.** Signals from the system — uptime, latency,
  cost — that indicate the product is sustainable.
- **Learning.** What observation would answer the research question, even
  if the experiment disproves the hypothesis?
- **Commercial success.** Include revenue or market position only when the
  project pursues those outcomes.

Specific signals beat aspirational metrics. "Median time from `git clone` to
first successful run is under five minutes" is a signal. "Users find it easy to
get started" is not.

For material measures, record baseline, target, measurement conditions,
evidence source, and owner. Mark missing values open rather than inventing
thresholds. Separate implementation acceptance from later adoption or outcome
measurement. A merged PR does not by itself establish either.

### 8. Constraints and assumptions

#### 8.1 Hard constraints

What cannot change regardless of design choices: regulatory requirements,
contractual obligations, technical platform requirements, budget ceilings,
deadline floors.

#### 8.2 Assumptions

What the work proceeds on faith of. Each assumption should have a named
consequence if it fails. "We assume users have a working Python installation"
is paired with "if they do not, onboarding fails at step one and a fallback is
required."

#### 8.3 Dependencies

External work the project relies on: other teams' deliverables, third-party
services, upstream library releases. Name the required capability and version,
provider, consumer, evidence, and exact unblock condition. State whether it
blocks discovery, a milestone, release, or outcome validation. Re-check stale
edges against current evidence; a related issue is not necessarily a blocker.
Do not change external trackers without authorization.

### 9. Open questions

Decisions that remain unresolved. For each:

- The question, stated precisely.
- Why it matters (what downstream work it gates).
- Criteria for resolution (what evidence or decision closes it).
- Owner, if known.
- Suggested resolution path: further elicitation, an ADR, an
  implementation spike, market research, etc.

A terms of reference with no open questions is either remarkably mature or
insufficiently interrogated. Most v0.1 documents will have several.

### Appendices

- **Stakeholder mapping table** (if useful and absent from §4).
- **References.** Sources cited in the document with URLs and access
  dates.
- **Glossary pointer.** A note directing readers to `docs/context.md`
  for terminology, and an inline mini-glossary if `context.md` does not exist
  yet.

## Failure modes

- **The purpose remains unclear.** Record what the user can say and what
  remains open. A learning question can justify a bounded experiment. If a
  decision still depends on missing evidence, suggest the smallest useful
  investigation and identify the decision it would inform.

- **Existing artefacts contradict each other.** README says one thing,
  the founder's pitch deck says another. Surface the conflict, ask which is
  authoritative, and record the resolution. If the conflict cannot be resolved
  in the session, mark it as an open question and identify who can resolve it.

- **The user wants to skip to design.** A frequent request. Push back
  briefly: a terms of reference completed in a single session pays for itself
  many times over in design conversations that no longer have to relitigate
  basic premises. If the user still wants to skip, do so — but record what is
  being skipped as an open question, so the design phase knows what it is
  operating without.

- **Solution-space material dominates the conversation.** The user
  keeps wanting to talk about architecture, technology choices, or features.
  Acknowledge each item, capture it as a candidate for the tech design
  document, and return to problem-space questions.

- **No prior art exists.** A genuinely greenfield project with no internal
  artefacts is rare. When it does happen, the document is built largely from
  elicitation, but Phase 0 still records any relevant external sources. Treat
  the prior-art catalogue as empty only when the search finds no relevant
  sources; missing internal artefacts do not imply that none exist. With an
  empty catalogue, Phase 1's provisional sketch consists entirely of `[OPEN]`
  items.

- **The project is downstream of a decision already made.** Sometimes
  the terms of reference is being written to justify a project that has already
  been chartered. The skill cannot un-charter the project, but it can ensure
  the document accurately reflects the constraints imposed by the prior
  decision — and surfaces the cost of those constraints as open questions or
  non-goals.

## Anti-patterns to avoid

- **The mission statement.** Aspirational copy without verifiable
  content. "We will revolutionise observability for cloud-native workloads"
  tells the reader nothing they can act on. Replace with the specific
  deficiency in current observability that the product addresses.

- **The persona zoo.** Five or more personas, each with a name,
  photo-like description, and quote, but no operational distinctions between
  them. Consolidate to the real distinctions.

- **The everything-in scope.** A goals section that lists twenty items
  and a non-goals section with one item. The scope is undefended. Challenge the
  missing boundary. Add only plausible exclusions or reduce scope; never invent
  non-goals to meet a numerical quota.

- **The aspirational user.** Describing the user the product hopes to
  attract, rather than the user it currently or initially serves. Phase 1 of
  any product is built for the user who shows up first.

- **JTBD as feature list.** "The user wants to filter the dashboard"
  is the solution. "When a sales rep is preparing for a customer call, they
  want to assess account health quickly, so they can lead with context" is the
  job. Rewrite features as jobs.

- **The buried assumption.** Constraints stated as facts. "Users have
  reliable internet" is an assumption, not a fact; treat it as one and pair it
  with a failure consequence.

- **The cosmetic non-goal.** "We will not build an artificial general
  intelligence" — no reader expected you to. Non-goals should record exclusions
  that a reasonable reader might have assumed were in scope.

- **Solution-shaped goals.** "Goal: build a CLI with subcommands for
  X, Y, Z" is a feature list disguised as a goal. The goal is what the CLI
  enables the user to do, not what shape the CLI takes.

## Tool integration notes

### Relationship to `tech-design-doc`

The terms of reference is the upstream input. A finished terms of reference
unblocks tech design by settling the problem statement, user definition, scope
boundaries, and constraints. The `tech-design-doc` skill's Phase 0 (Intake and
scoping) should explicitly read `docs/terms-of-reference.md` if present.

If solution-space decisions surface during elicitation, capture them as
candidates for the design document — do not absorb them into the terms of
reference.

### Relationship to `roadmap-doc`

Hand off goal IDs, acceptance status, non-goals, and success criteria to
both roadmap skills. Each phase tests an Idea about how to advance one or
more Goals. Several Ideas may serve the same Goal. The accepted ToR owns
the goal definitions. The roadmap owns the hypotheses and their sequence.

Both roadmap skills can proceed without a ToR. When introducing one later,
reconcile existing goal references using `references/problem-contract.md`.

### Relationship to `docs/context.md`

The terms of reference introduces domain vocabulary that should ultimately live
in `context.md` (the ubiquitous language document). Where `context.md` exists,
cross-reference it. Where it does not, the terms of reference is often the
artefact that motivates its creation; flag this in the handoff.

### Relationship to ADRs

Hard-to-reverse decisions surfaced during elicitation are ADR candidates. The
skill identifies them; the user (or a separate ADR skill) writes them. Do not
embed ADR-shaped content in the terms of reference itself — pointer-and-summary
is enough.

### df12 copy skill

If producing a terms of reference for a df12 Productions product, load the
`df12-copy` skill for voice and style enforcement. The editing pass should then
apply both the editing checklist from `tech-design-doc` and the self-check from
`df12-copy`.

## Key constraints

- British English, Oxford spelling (-ize, -our, -re, -yse).
- Sentence-case headings.
- 80-column paragraph wrapping, 120-column code wrapping.
- Active voice unless the agent is genuinely unknown or irrelevant.
- Use tables where they clarify comparisons or structured data.
- Companion documents referenced by path, not by hyperlink alone.
- One question per elicitation turn; persist progress after each
  resolution.
- Open questions section is mandatory, even if empty (in which case
  record explicitly that no open questions remain).
