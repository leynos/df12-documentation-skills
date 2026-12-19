---
name: release-notes
description: Compile, revise, review, or post reader-facing GitHub release notes for a specific version. Use for release announcements, first stable releases, prereleases, patch releases, migration summaries, and replacing generated pull request lists with evidence-led release narratives.
---

# Release notes

Write for someone deciding whether to adopt, upgrade, or keep using a release.
Explain the delivered capability, its practical consequences, and the
conditions under which it works. A list of merged pull requests is source
material, not release notes.

Keep this artefact distinct from the Common Changelog maintained by
`$changelog`. Use that skill for `CHANGELOG.md`; use this one for the
reader-facing release body. Do not regenerate the changelog as a side effect.

## 1. Establish the release boundary

Identify the repository, exact target tag (including any `v` prefix), release
type, and intended audience. Read repository instructions and release policy.
For an existing GitHub release, fetch its ID, tag, body, title, draft and
prerelease state, and linked assets. Prefer the GitHub app or connector when it
supports the operation; otherwise use authenticated GitHub CLI or API access.
Do not infer a release from a similarly named tag or package version.

Resolve the target tag to its commit, including peeling annotated tags. Read
files at that commit, not the default branch or current working tree. Identify
the previous relevant released version in the same release line, using release
records, tag ancestry, and the project's versioning policy. Do not select the
newest tag by string sort or publication date alone.

- First release: describe the product as shipped; no previous tag is needed.
- First full release after betas: describe the complete shipped product and
  distinguish changes since the betas. Identify the supported migration
  starting points and the exact comparison baseline.
- Stable promotion: distinguish the delta since the release candidate from
  the cumulative changes since the previous stable release.
- Patch or backport: compare against the previous release on that maintenance
  line, not the latest release on the main branch.
- Prerelease: state its maturity, purpose, and material known limitations.
  Do not represent it as generally available or stable.

If a proposed baseline is not an ancestor, investigate backports and divergent
release lines; do not silently substitute the merge base. Ask for clarification
when the scope remains ambiguous. State the actual baseline in the notes or
comparison link. For untagged preparation, use an explicitly identified
candidate commit and label the notes as a draft; do not claim publication.

Use the target and baseline commit SHAs for history inspection:

```bash
git log --oneline "$baseline_sha..$target_sha"
git diff --stat "$baseline_sha" "$target_sha"
git diff "$baseline_sha" "$target_sha" -- path/to/changed/file
```

For a first release, inspect the target tree and its history instead. Reconcile
direct commits, squashed and merged pull requests, cherry-picks, reverts, and
follow-ups against the final tree. Retrieve all relevant pages when using an
API; do not mistake a truncated comparison for the full range.

## 2. Build the evidence before writing

Start with the existing release body, changelog, and commit range. Collect the
following at the release commit, as applicable:

- README, public user and installation guides, migration guide, CLI help or
  public API documentation, examples, package manifests, and feature flags.
- Implementation and tests for the significant claims, especially when the
  documentation conflicts with a change or a proposed feature.
- Release assets, package registry records, packaging manifests, release
  admission or CI results, and downstream examples at pinned revisions.
- Relevant issues, pull requests, and security advisories for context,
  attribution, and limitations. A closed issue, approved design, or merged plan
  is not evidence of delivered functionality.

Keep a working claim-to-evidence record with the proposed user-facing claim,
source link or ref, and qualification (shipped by default, opt-in,
platform-specific, planned, or unverified). Separate actual release evidence
from intended release policy: a workflow requiring a check does not establish
that the check passed for this release.

For each important change, identify who benefits, the contract or behaviour
that changed, and any action required. Group related work into capabilities or
outcomes. Collapse fixups and omit reverted changes, routine dependency bumps,
internal restructuring, and CI churn unless they change the distributed
product, security, compatibility, or a substantiated user-facing guarantee.
Keep material regressions, breaking changes, security fixes, performance
changes, and attribution even when they are awkward.

Resolve contradictory evidence against the release artefact and implementation.
Distinguish available source features from default binaries, build support from
tested platforms, and reproducibility conditions from universal guarantees. Do
not infer safety, compatibility, or performance from a test name. Observe the
project's disclosure policy for security issues; do not publish non-public
security details or private operational information.

## 3. Write a release narrative

Read the [Netsuke v0.1.0 exemplar](references/netsuke-v0.1.0.md) for a full
first-release narrative. It is a historical style example, not a source of
facts about other releases.

Use the following information order, adjusting headings and length to the
release. Omit sections that would be empty or ceremonial.

1. **Opening:** identify the product and version. In one or two paragraphs,
   explain what it does, the job it serves, and why this release matters. A
   short, concrete tagline is optional; never substitute one for the
   explanation. For an established project's patch, lead with the fix and its
   impact rather than reintroducing the whole product.
2. **What the release delivers:** group capabilities or changes by user
   benefit, not pull request chronology. Give each a concrete, descriptive lead
   and enough technical detail to understand the contract. Distinguish new
   behaviour from features already available.
3. **A first build / worked example:** when a new capability warrants it,
   give the smallest sufficient end-to-end example with its prerequisites,
   actual commands or API calls, and observable result. Derive the example from
   the target revision and exercise it safely against that version. If
   execution is unavailable, state the verification limit or use a smaller,
   verified example; never present an inferred example as tested.
4. **Install / upgrade:** provide the actual package and executable names,
   version selection, supported platforms, distribution formats, and required
   runtimes or external tools. Distinguish binaries from source builds,
   toolchain requirements, and optional features. Link the relevant versioned
   installation guide and release assets. Use a compact table only when it
   clarifies platform/package differences. Do not advertise absent assets or
   claim that an artefact has a checksum unless verified.
5. **Real projects / validation:** where evidence exists, show actual use,
   examples, or release-specific verification. Name what the evidence
   establishes, link pinned downstream revisions or release checks, and
   distinguish a migration canary from production adoption.
6. **Safety and correctness:** if material, describe concrete semantics,
   trust boundaries, limitations, and verification scope. A safety improvement
   is not a claim of sandboxing or comprehensive security.
7. **Migration:** identify the previous supported versions, breaking
   changes, changed defaults, renamed or removed interfaces, required
   configuration or data changes, and remedies. Link the migration guide. Move
   urgent compatibility, security, yanking, or upgrade warnings near the top
   rather than hiding them in this section.
8. **Current boundaries:** state material missing capabilities, feature
   gates, unsupported environments, interface stability, and known limitations.
   Separate proposed next steps from delivered functionality. Link the roadmap
   only when it clarifies a relevant boundary.
9. **Documentation and change history:** link the most useful versioned
   documentation, licence if appropriate, and exact comparison range. Where
   there is no prior tag, link the release tree or changelog instead. Preserve
   required contributor credits and advisory or yanking notices.

Scale to the change: a narrow patch may need only a short opening, concrete
fixes, upgrade implications, and references. A first full release may need
several sections and a worked example. Do not force the exemplar's headings or
a fixed word count onto every release.

## 4. Edit for the df12 voice

Use `$df12-copy` and `$en-gb-oxendict-style` when installed. In their absence,
apply these rules directly:

- Write compressed, precise, dry, grounded prose in British English with
  Oxford spelling. Preserve exact identifiers, CLI flags, and package names.
- Lead with the point. Define unfamiliar terms at first use. Do not assume
  the reader knows the codebase, project's history, or adjacent tools.
- Prefer short descriptive headings, concrete verbs, and bold feature leads
  followed by supporting detail. Give conditions next to the claim.
- Cut generic excitement, superlatives, startup vocabulary, commit prefixes,
  PR-by-PR summaries, and development process theatre. Never invent adoption,
  testimonials, metrics, or comparative superiority.
- Use GitHub-flavoured Markdown, fenced code blocks with language identifiers,
  and reference-style links where they improve readability. Wrap prose at 80
  columns and use absolute links to the exact tag or commit for release
  evidence. Use the precise compare URL, not a floating branch.
- Keep the title and opening distinct: the release title should identify the
  version, not repeat a decorative banner in the body.

## 5. Qualify the final body

Before posting, review every consequential claim against the evidence record.
Check the release scope, the commands and expected result, the install matrix
against actual assets, dependency and feature requirements, migration paths,
known boundaries, and all links. Review the whole rendered Markdown for
readability and remove unresolved placeholders or internal evidence notes.

Treat missing critical information (such as an ambiguous target, unconfirmed
breaking migration, or contradictory distribution instructions) as a blocker to
posting. Omit or qualify non-critical unverified claims and report the
omissions. Do not fabricate completeness. Keep the candidate notes intact when
posting is blocked.

## 6. Post to an existing release

Distinguish drafting, reviewing, and posting. If asked only to compile or
review, deliver the Markdown for review without modifying GitHub. An explicit
request to post or replace the notes authorizes updating the specified release
body only.

- Inspect the existing notes before replacing them. Preserve material
  warnings, notices, credits, and manually maintained links unless the user
  directs otherwise. Do not append a generated PR log to the curated narrative.
- Re-fetch the exact release by ID immediately before writing. Confirm its
  repository, tag, resolved commit and draft/prerelease state still match the
  evidence used for drafting. If the existing body or asset inventory changed
  concurrently, reconcile and revalidate before retrying.
- Guard the release-body write against concurrent edits. Use a conditional
  write that fails when the body has changed since the re-fetch if the update
  endpoint supports one. GitHub's release update endpoint has no such
  precondition: when one is unavailable, require confirmation that no other
  editor is changing the release before writing, and state the residual race in
  the final report.
- Require the tag to exist for posting to a published release. For an
  existing untagged draft release, post only if the user requests draft notes
  and the release target resolves to the agreed candidate commit; label the
  notes provisional and distinguish planned from observed assets.
- Prefer a release-body update operation on the connector if available.
  Otherwise use GitHub CLI with the verified numeric release ID. Never choose a
  release by the `latest` endpoint. If authentication, write access, immutable
  release policy, or an unresolvable target prevents the update, return the
  prepared Markdown and the precise blocker.
- Modify only the body. Do not create a release or tag, move a tag, publish
  a draft, change its prerelease/latest state, change the title or target,
  upload/delete assets, or invoke release automation. These are distinct
  operations outside this skill.

For the CLI fallback, write the finished Markdown to a temporary file using a
single-quoted heredoc delimiter (or another literal file writer); never
interpolate release text into shell arguments. With `repo` set to the verified
`owner/name`, `release_id` to the verified numeric ID, and `notes_file` to the
validated Markdown file, read the release, confirm that no other editor is
changing it, and patch only the body:

```bash
gh api "repos/$repo/releases/$release_id"
# After the identity, evidence, and concurrency checks above:
gh api --method PATCH "repos/$repo/releases/$release_id" \
  -F "body=@$notes_file"
gh api "repos/$repo/releases/$release_id"
```

Skip the patch if the body already matches. After the update, compare the
retrieved body with the file and check that the tag, title, draft and
prerelease state, target and assets remain unchanged. Do not treat a successful
command alone as proof that the right release contains the notes. Report the
verified release URL, target and comparison baseline, whether the body was
updated or already matched, any residual race between the final re-fetch and
the PATCH, and any material unresolved limitations. If verification fails,
report the discrepancy rather than claiming success.
