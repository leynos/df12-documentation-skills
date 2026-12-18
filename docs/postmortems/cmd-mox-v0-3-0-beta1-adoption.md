# Postmortem: adopting CmdMox v0.3.0-beta1

*An evidence-led review of upgrading this repository from CmdMox 0.2.0 to
v0.3.0-beta1, covering the documentation, API, engineering outcome, performance
and upstream feedback.*

The adoption was tracked in
[issue #26](https://github.com/leynos/df12-documentation-skills/issues/26).
Release verification, the migration-section mapping and the real-process
inventory are in the [CmdMox adoption record](../cmd-mox-adoption.md). Raw
benchmark data and failure-detection mutation evidence are published under
[`docs/validation/2026-12-18-cmd-mox-adoption/`](../validation/2026-12-18-cmd-mox-adoption/README.md).

## Executive summary

- **The upgrade is correct and small.** The published `0.3.0b1` wheel and
  sdist were verified against the annotated tag and Sigstore attestation;
  `make check-fmt`, `make lint`, `make typecheck` and `make test` all passed
  with 323 tests, and five representative mutations still produce the expected
  CmdMox verification failures on both 0.2.0 and 0.3.0b1, with commands, exit
  statuses and output recorded in the validation evidence.
- **Shim startup regressed by roughly 55–75 ms per invocation.** Interleaved
  measurements show successful shim calls rising from 90.11 ms to 144.95 ms and
  error-path calls from 88.17 ms to 144.68 ms, while controller lifecycle
  overhead rose only from 1.07 ms to 1.30 ms per cycle. Aggregate test-suite
  timing did not show a reliable regression because it is dominated by
  unrelated tests and shared-host variance. The regression is reported in
  [CmdMox #538](https://github.com/leynos/cmd-mox/issues/538).
- **Python 3.12 can break a shim before IPC starts.** Running the supported
  `make test` gate with Python 3.12.13 failed 9 of 323 tests before the
  Makefile mitigation, while 0.2.0 passed 323 of 323 on the same interpreter;
  direct `.venv/bin/pytest` with a `PATH` that resolved system Python 3.12.15
  failed 9 of 27 CmdMox tests. The 0.3.0b1 shim imports `uuid` before
  bootstrapping and `cmd_mox/platform.py` shadows the standard library. The
  `test` recipe now sets `PYTHONSAFEPATH=1`, which keeps the symlinked shim's
  directory off `sys.path` and lets the unmodified package pass 323 of 323 on
  Python 3.12.13; the default uv-gate environment (Python 3.15.2) also passes.
  This is upstream issue [#425](https://github.com/leynos/cmd-mox/issues/425),
  with downstream evidence added in a comment.
- **The migration guides were adequate but not sufficient for every failure
  mode.** Migration sections 4, 8 and 12 directly matched the repository; the
  table-driven guide made the scope easy to establish. The guide did not
  explain the Python interpreter requirement for shims, which is upstream issue
  [#535](https://github.com/leynos/cmd-mox/issues/535),
  and the users' guide has known internal contradictions tracked in
  [#536](https://github.com/leynos/cmd-mox/issues/536) and
  [#537](https://github.com/leynos/cmd-mox/pull/537).
- **Diagnostics and count validation improved.** Error-path output is cleaner:
  0.2.0 emitted 89 `IPC received malformed JSON` tracebacks in one benchmark
  (95,675 bytes of stderr), while 0.3.0b1 emitted none, and verification output
  is now compact and structured. The `times(0)` mocks remain effective.

## Scope and migration method

The repository used CmdMox in two test modules at baseline revision
`2aa55237cdb7c81b1056a15dffff36260d9a28bd`. Both requested the `cmd_mox`
fixture with `auto_lifecycle=False`, used mocks and one stub, and called
`replay()` and `verify()` explicitly. No production code used CmdMox.

The adoption:

1. Resolved PyPI `cmd-mox==0.3.0b1`, the GitHub release tag and the annotated
   tag's target commit independently; verified both distribution hashes and the
   Sigstore bundle; confirmed the sdist and wheel correspond byte for byte with
   the tagged package source.
2. Vendored the users' guide and migration guide from the tag commit with the
   `agent-helper-scripts` vendoring tool, verifying markers, links and
   reproducibility.
3. Mapped every section of the migration guide against repository usage and
   classified each external command as CmdMox-covered, newly covered, or
   deliberately real.
4. Applied the two applicable migration changes, pinned the dependency and
   regenerated `uv.lock`.
5. Ran the repository gates, mutation checks, benchmarks and postmortem.

The tracked code change was small (three insertions and two deletions across
the two test modules); the bulk of the effort was verification, evidence
collection and analysis.

## Documentation

### What worked

- The migration guide's **impact table** let the repository reject sections
  1–3, 5–7, 9–11 and 13–20 quickly and focus on the few relevant sections. The
  sections are individually linked, so a reviewer can jump directly to the
  governing rule.
- **Section 8** (close standard input) supplied the exact `stdin` treatment
  and a tested example. Adding `stdin=subprocess.DEVNULL` to the two
  shell-running test helpers was mechanical and unambiguous.
- **Section 12** clearly stated that `cmd_mox.ipc` re-exports remain
  importable while the documented public package is `cmd_mox`. The public
  `from cmd_mox import CmdMox, Invocation` form was easy to adopt, and the
  guide's statement that these are not compatibility promises made the choice
  clear.
- **Section 4** explained that counts on mocks remain validated, that spies
  with explicit counts are verified, and that `times(0)` is valid. Repository
  uses pass non-negative integers, so no change was needed.
- The user's guide's **"Control the lifecycle"** and **"Handlers"** sections
  were clear enough to confirm that `auto_lifecycle=False` with explicit
  `replay()`/`verify()` remains supported and that `runs()` handlers receive an
  `Invocation` with `args` and `env`.
- The generated guides carry unambiguous provenance notices, and their
  `tested-example` and `illustrative-example` markers make the difference
  between executable and illustrative snippets visible.

### Gaps and ambiguity

- **Shim interpreter requirement.** The users' guide did not state that a
  shim is a `#!/usr/bin/env python3` script resolved from the caller's `PATH`.
  When a direct test invocation put system Python 3.12 first on `PATH`, the
  failure appeared as `import uuid` failing on a shadowed `platform` module,
  with no CmdMox framing. Diagnosing it required inspecting `cmd_mox/shim.py`,
  `cmd_mox/_shim_bootstrap.py`, and the import graph. This is upstream issue
  [#535](https://github.com/leynos/cmd-mox/issues/535).
- **Platform shadowing was not documented as a known hazard.** The shim's
  bootstrap path exists to cope with `cmd_mox/platform.py` shadowing the
  standard library, but the guide does not describe the failure or the
  condition under which the bootstrap runs too late. The root cause is upstream
  issue [#425](https://github.com/leynos/cmd-mox/issues/425).
- **Users' guide contradictions.** The guide's record/replay fallback and
  example-execution wording contradict other sections, and one heading uses the
  second person. These are recorded upstream as
  [#536](https://github.com/leynos/cmd-mox/issues/536), with clarifying changes
  in [#537](https://github.com/leynos/cmd-mox/pull/537). This repository does
  not use record/replay, so the adoption was unaffected, but a new adopter
  could be misled.
- **Public import examples are inconsistent.** The users' guide uses
  `from cmd_mox.ipc import Invocation` in several examples even though
  `Invocation` is exported from `cmd_mox`. The migration guide's section 12 says
  `cmd_mox.ipc` remains importable, so this is not incorrect, but a strict
  "public package only" policy needs a reader to notice the top-level export in
  `cmd_mox.__all__`. The migration guide could name the top-level import for
  common types such as `Invocation`.
- **Shim startup cost was not discussed.** Neither guide mentions performance
  characteristics of shim startup, so the regression between 0.2.0 and 0.3.0b1
  was not discoverable from documentation and required profiling.
- **Runnable examples do not close standard input.** Both guides show
  `subprocess.run(...)` examples that launch a shim without `stdin=DEVNULL` or
  `input=...`. CmdMox 0.3 bounds shim stdin capture, so a copied example
  inherits an open input stream and fails after the stdin timeout unless the
  reader also applies the troubleshooting advice. The user's guide's claim that
  every Python example can be copied as it stands is therefore unsafe for
  subprocess examples. This is upstream issue
  [#539](https://github.com/leynos/cmd-mox/issues/539).

### Documentation changes that would reduce friction

1. State in the users' guide, near the first test and the absolute-path
   recipe, that a shim needs a usable `python3` on the caller's `PATH` and that
   a test controlling `PATH` should ensure the intended interpreter resolves
   first.
2. Document the `cmd_mox/platform.py` shadowing failure and the bootstrap
   ordering constraint for anyone running under Python 3.12 or invoking shims
   directly.
3. Prefer `from cmd_mox import Invocation` in documentation examples and list
   the public exports once, while retaining the note that `cmd_mox.ipc` is also
   a supported import path.
4. Resolve the contradictions tracked in #536 and publish #537's corrections
   with the next release.
5. Add a short "performance and startup" note describing the shim process
   cost and how import-time changes affect per-invocation latency.
6. Pass `stdin=subprocess.DEVNULL` or `input=...` in every runnable subprocess
   example that launches a shim, or state beside each example that input must
   be closed (tracked in #539).

## API flexibility

CmdMox expressed every requirement in the repository's tests without any CmdMox
wrapper, patch or private API use:

- **Deterministic command responses.** `mock` and `stub` with `returns()` and
  `runs()` supplied fixed stdout, stderr and exit codes for `mktemp`, `git`,
  `gh`, `unlink` and `rmdir`.
- **Exact argument matching.** `with_args("-d")` and `with_args("")` matched
  the documented shell calls, and mutation checks confirmed that an extra
  argument or changed command is rejected.
- **Call-count verification including zero.** `times(4)`, `times(1)` and
  `times(0)` worked as documented; calling a zero-count command failed with
  `UnexpectedCommandError` under both versions.
- **Handler dispatch.** `.runs(_external_response)` handled multiple `git`
  subcommands through one double, which is also the migration guide's
  recommended pattern when a command is invoked more than one way.
- **Fixture integration.** The pytest fixture composed naturally with
  `pytest.mark.parametrize`, `tmp_path`, dataclass descriptors and explicit
  `replay()`/`verify()`. No ordering or cross-test state issues appeared in
  serial execution.

### What could not or should not use CmdMox

No tested requirement was blocked by a missing CmdMox capability. Some
processes were deliberately left real:

- The POSIX `sh` process executes the exact documented shell blocks and
  cleanup functions. Mocking the shell would remove the shell syntax,
  redirection, `set -eu` and `EXIT`-trap behaviour under test. CmdMox documents
  that it intercepts programs, not shell syntax, so this boundary is
  appropriate.
- Filesystem cleanup tests that assert `unlink` and `rmdir` effects on real
  directories use real processes to avoid circular verification in which the
  mock and the code under test validate one another's assumptions. The unsafe
  empty-directory-value case is mocked.
- Makefile wiring tests, `git ls-files` checks, validator subprocess tests and
  the vendored `scripts/uv_gate.py` process wrapper deliberately exercise the
  real executable or script. Mocking them would remove the contract under test.

The abstractions did not require repository-specific extensions. The proposed
improvements below are documentation and performance fixes, not feature
requests that would overfit this repository.

## API ergonomics

### What is easy

- **Names and types.** `mock`, `stub` and `spy` are self-explanatory;
  `with_args`, `returns`, `runs`, `times`, `replay` and `verify` read as a
  straightforward lifecycle. `Invocation` exposes typed `args`, `env` and
  `stdin`, and the pytest fixture is typed as `CmdMox`.
- **Control of the lifecycle.** `auto_lifecycle=False` combined with explicit
  `replay()` and `verify()` is understandable, and the precedence order for the
  fixture parameter, marker, command line and ini setting is documented.
- **Failure messages.** In 0.3.0b1, `UnexpectedCommandError` reports
  `Expected`, `Actual` and `Reason`; `UnfulfilledExpectationError` reports
  expected calls, observed calls and recorded invocations. The output is
  structured and much easier to scan than the 0.2.0 output, which included
  unrelated malformed-JSON tracebacks.
- **Count validation.** Rejecting invalid counts at configuration time and
  verifying explicit spy counts is a clearer contract than deferring failures
  to verification.

### Surprising behaviour and friction

- **Shim interpreter resolution is implicit.** A shim executed through a
  symlink and shebang silently depends on the caller's `PATH`. The failure
  under Python 3.12 is opaque; see upstream issues #425 and #535.
- **Per-invocation latency increased materially.** The ergonomic cost of
  adding a CmdMox double is low in code, but each shim invocation now costs
  roughly 55–75 ms more in the measured environment. That is noticeable in
  suites with many mocked commands.

### Before and after examples

The applicable migration changes are small. The public package import and the
closed standard input are the only test-source edits.

**Public import (migration section 12).**

Before:

```python
if TYPE_CHECKING:
    from cmd_mox import CmdMox
    from cmd_mox.ipc import Invocation
```

After:

```python
if TYPE_CHECKING:
    from cmd_mox import CmdMox, Invocation
```

**Closed standard input (migration section 8).**

Before:

```python
result = subprocess.run(
    [_find_posix_shell(), "-ec", _extract_documented_workflow(workflow)],
    capture_output=True,
    check=False,
    cwd=tmp_path,
    text=True,
)
```

After:

```python
result = subprocess.run(
    [_find_posix_shell(), "-ec", _extract_documented_workflow(workflow)],
    capture_output=True,
    check=False,
    cwd=tmp_path,
    stdin=subprocess.DEVNULL,
    text=True,
)
```

The temporary-file cleanup helper received the same `stdin=subprocess.DEVNULL`
addition. No CmdMox calls, handler signatures or assertions changed.

## Engineering outcomes

### Test-support code and dependency changes

Summary of the tracked diff, excluding generated documentation:

- Test modules: **+3 / −2 lines** (net **+1 line**) across
  `tests/test_documented_workflows.py` (+2/−2) and
  `tests/test_temporary_file_cleanup.py` (+1/−0).
- Production code: **0 lines** changed.
- Dependency manifest: `cmd-mox` changed from unconstrained to
  `cmd-mox==0.3.0b1`, and the `cmd_mox` marker declaration now names the new
  `fail_fast` option (`pyproject.toml`, +2/−2).
- Lockfile: `uv.lock` changed only the `cmd-mox` version, hashes, sizes,
  upload times and dependency specifier; all other locked packages were
  unchanged.
- Makefile: the `test` recipe sets `PYTHONSAFEPATH=1` before the uv-gate
  invocation, with a comment explaining the Python 3.12 mitigation.
- Local helpers or CmdMox patches: **none added, none removed, none
  retained**. The repository never had a CmdMox wrapper. The `test` recipe's
  `PYTHONSAFEPATH=1` is a standard CPython interpreter setting for upstream
  #425, not a CmdMox patch or wrapper.
- Dependencies: the installed package set remained 31 distributions before
  and after; `cmd-mox` moved from 0.2.0 to 0.3.0b1, and no dependency was
  introduced or eliminated.

### Failure-detection evidence

The five representative mutation checks were reproduced on baseline 0.2.0 and
candidate 0.3.0b1 with exact commands, exit statuses, raw pytest output and
restoration checks published under
[`docs/validation/2026-12-18-cmd-mox-adoption/`](../validation/2026-12-18-cmd-mox-adoption/README.md#failure-detection-mutation-checks).
Every run exited 1 with the expected CmdMox verification error. The baseline
missing-preflight module run emitted four `IPC received malformed JSON`
tracebacks in 26,785 bytes of raw output, and each other baseline run emitted
one; the candidate runs emitted none. Temporary edits to
`skills/commit-message/SKILL.md` and `skills/pr-creation/SKILL.md` were
reverted with `git checkout --`, and both worktrees reported no tracked changes
in `restoration.txt`.

### Migration effort and difficulties

The implementation itself was a small edit. Most effort went into verifying the
release and producing trustworthy evidence:

- Establishing that the PyPI artifacts, GitHub release assets and annotated
  tag commit corresponded required separate checks and byte-level comparison of
  170 package files.
- Vendoring and re-running the vendoring tool required pointing it at a local
  clean checkout at the verified commit and checking reproducibility in a
  second directory.
- Benchmarking on a shared host with fluctuating load required interleaving
  baseline and candidate runs, both before and after each other, and repeating
  the complete suite, target modules and microbenchmarks.
- Diagnosing the Python 3.12 failure required isolating the `PATH` difference,
  reproducing the `uuid`/`platform` shadowing, and running the supported gate
  under Python 3.12.13. The test recipe now sets `PYTHONSAFEPATH=1`; no CmdMox
  source or wrapper was changed, and the supported gate path remains the
  documented workflow.
- No CmdMox documentation example or API call needed to be wrapped, forked or
  patched to complete the upgrade.

### Retained technical debt and limitations

- The dependency is pinned to an exact beta (`==0.3.0b1`). A later move to a
  non-beta release requires a deliberate re-verification and re-vendoring step.
- The shim startup regression (upstream #538) remains open. The repository's
  suite is still fast in aggregate, but per-invocation cost is higher.
- The Python 3.12 shim bootstrap defect (#425) remains open upstream. The
  `test` recipe sets `PYTHONSAFEPATH=1` so the supported `make test` gate
  passes on Python 3.12.13; direct `.venv/bin/pytest` on Python 3.12 requires
  `PYTHONSAFEPATH=1` and `.venv/bin` first on `PATH`.
- Linux is the only supported platform for the documented workflows, tests and
  maintenance gates; macOS and Windows are explicitly unsupported (see the
  [developers' guide](../developers-guide.md#supported-platform)). Parallel
  test execution with `pytest-xdist` was not measured; the repository does not
  depend on `pytest-xdist`.
- The vendored guides are pinned to `v0.3.0-beta1`. They will drift from
  upstream and must be refreshed with the vendoring tool; hand edits are
  prohibited.

## Performance

### Methodology and environment

Measurements were taken on 18 December 2026 during the adoption. Baseline and
candidate worktrees were:

- Baseline: `/home/leynos/git/issue26-baseline-worktree`, detached at
  `2aa55237cdb7c81b1056a15dffff36260d9a28bd`, with its own `.venv` containing
  `cmd-mox 0.2.0`.
- Candidate: the worktree for issue #26, with its own `.venv` containing
  `cmd-mox 0.3.0b1`.

Both worktrees used the same Python executable
(`/home/leynos/.local/share/uv/python/cpython-3.15.2+freethreaded-linux-x86_64-gnu/bin/python3.15t`),
the same dependency set apart from CmdMox, and the same benchmark scripts. The
host was Rocky Linux 10.2 on kernel `6.12.0-211.62.1.el10_2.x86_64` with 24
logical CPUs reported by `nproc`. The host was shared with other work and had
significant background load; the load average was observed between roughly 20
and 44 during the campaign.

Measurements were interleaved: each round ran baseline and candidate in
alternating order, and repeated rounds reversed the order. Subprocess
invocations set `stdin=subprocess.DEVNULL`, captured output, and used no shell.
Each microbenchmark used the same Python environment and the same CmdMox API
calls on both versions.

### Workloads

1. **Controller lifecycle microbenchmark.** In one process, 25 cycles of
   `with CmdMox() as mox: mox.stub("cmd-mox-bench").returns(stdout="");
   mox.replay()`
   per sample; five samples per round, four rounds per version. This excludes
   process startup and per-shim startup; it measures controller setup, shim
   directory and socket setup, replay and teardown.
2. **Successful shim invocation.** Inside one `CmdMox`, a stub returns
   `stdout="ok\n"`; 20 sequential `subprocess.run([shim], ...)` calls per
   sample, three samples per round, four rounds per version. Each sample
   includes process creation, Python interpreter startup, shim imports, IPC
   round trip, response writing and process exit.
3. **Error-path shim invocation.** Inside one `CmdMox`, a mock with
   `times(20)` returns `exit_code=64`; 20 sequential invocations per sample,
   one sample per round, four rounds per version.
4. **Fresh-process startup and import.** Two separate probes:
   - A symlinked shim invoked with `CMOX_IPC_SOCKET` unset so it stops after
     startup and imports with `IPC socket not specified`; 12 alternating
     samples per version.
   - `python -X importtime` and `python -c 'import cmd_mox.shim'` in fresh
     processes, with 10 alternating samples per version for the interleaved
     probe; single-run profiles were also retained.
5. **Pytest target modules.** The two CmdMox modules
   (`tests/test_documented_workflows.py` and
   `tests/test_temporary_file_cleanup.py`), 27 tests, four alternating rounds
   per version.
6. **Full test suite.** `pytest -v tests`, 323 tests, two alternating rounds
   per version. Standalone three-run timings were also recorded before and
   after the change, but are not used as the primary comparison.

The raw output files are published under
[`docs/validation/2026-12-18-cmd-mox-adoption/`](../validation/2026-12-18-cmd-mox-adoption/README.md).
The temporary benchmark scripts used to collect them were local scratch
tooling and are not committed. The workloads above define the measurements; the
[evidence README](../validation/2026-12-18-cmd-mox-adoption/README.md#reproduction)
records the environment, commands, alternation and sample counts needed to
reproduce them.

### Raw results and interpretation

*Table 1: Interleaved microbenchmark results (4 rounds; shim and error samples
are per invocation).*

| Workload             | 0.2.0 median | 0.2.0 range     | 0.3.0b1 median | 0.3.0b1 range    | Difference         |
| -------------------- | ------------ | --------------- | -------------- | ---------------- | ------------------ |
| Controller lifecycle | 1.07 ms      | 0.90–3.21 ms    | 1.30 ms        | 1.03–5.66 ms     | +0.23 ms (+21.5%)  |
| Successful shim call | 90.11 ms     | 77.11–102.70 ms | 144.95 ms      | 117.89–171.12 ms | +54.84 ms (+60.9%) |
| Error-path shim call | 88.17 ms     | 81.79–93.04 ms  | 144.68 ms      | 115.16–148.98 ms | +56.51 ms (+64.1%) |

Each median is over all samples from all rounds: 20 lifecycle samples, 12
successful shim samples and 4 error-path samples per version. The shim increase
is consistent across all four rounds and in both directions of the alternating
order; it is well outside the within-round range. The smaller lifecycle
increase is real in direction but its absolute size is under 0.3 ms per cycle
and less important than the per-invocation cost.

*Table 2: Fresh-process shim startup and import measurements.*

| Probe                                                      | 0.2.0 median | 0.2.0 range      | 0.3.0b1 median | 0.3.0b1 range    | Difference          |
| ---------------------------------------------------------- | ------------ | ---------------- | -------------- | ---------------- | ------------------- |
| Shim startup to IPC error (12 samples)                     | 122.24 ms    | 100.26–188.42 ms | 195.86 ms      | 166.49–212.69 ms | +73.62 ms (+60.2%)  |
| `python -c 'import cmd_mox.shim'` (10 samples)             | 197.31 ms    | 149.38–269.11 ms | 300.75 ms      | 220.00–370.11 ms | +103.43 ms (+52.4%) |
| Plain interpreter startup (`python -c 'pass'`, 10 samples) | 25.37 ms     | 16.02–77.37 ms   | 37.51 ms       | 15.34–81.03 ms   | +12.14 ms (noisy)   |
| `-X importtime` cumulative `cmd_mox` (10 samples)          | 55.6 ms      | 38.2–86.8 ms     | 82.1 ms        | 55.3–107.4 ms    | +26.5 ms (+47.7%)   |

The startup probe stops before IPC (`IPC socket not specified`), so the
increase cannot be attributed to server-side response handling. The import-time
profile is noisy under shared-host load, but the direction agrees with the
wall-clock probes. In a single representative `-X importtime` profile, the
0.3.0b1 import graph added `cmd_mox._diagnostic_format` (~51 ms cumulative),
which imports `cmd_mox.test_doubles`, and `cmd_mox._argument_redaction`; the
controller now imports the diagnostic formatting chain on the shim startup
path. Module-level `import uuid` in `cmd_mox/shim.py` also runs before
bootstrap in 0.3.0b1, unlike 0.2.0's function-local import.

*Table 3: Pytest workloads (interleaved). The `Max RSS` column reports the
cumulative child high-water mark from `RUSAGE_CHILDREN`, not per-run memory; it
is not comparable across rows.*

| Workload       | Version | Runs                         | Median   | Min–max         | Failures | Max RSS    |
| -------------- | ------- | ---------------------------- | -------- | --------------- | -------- | ---------- |
| Target modules | 0.2.0   | 8.823, 8.931, 9.036, 9.490 s | 8.983 s  | 8.823–9.490 s   | 0        | 76,408 KiB |
| Target modules | 0.3.0b1 | 5.958, 6.736, 7.456, 7.504 s | 7.096 s  | 5.958–7.504 s   | 0        | 76,408 KiB |
| Full suite     | 0.2.0   | 47.857, 49.176 s             | 48.516 s | 47.857–49.176 s | 0        | 85,912 KiB |
| Full suite     | 0.3.0b1 | 41.152, 41.748 s             | 41.450 s | 41.152–41.748 s | 0        | 79,692 KiB |

The aggregate pytest results show 0.3.0b1 running faster than 0.2.0 in these
samples, which contradicts the per-shim microbenchmarks. This is attributed to
confounding factors rather than a CmdMox speed-up: only two full-suite rounds
and four target-module rounds were collected, the target modules include many
non-CmdMox Hypothesis and BDD tests, the host load varied substantially, and
0.2.0 emitted repeated malformed-JSON tracebacks (89 in the benchmark stderr
alone; 95,675 bytes) while 0.3.0b1 emitted none. The aggregate timings
therefore do not isolate CmdMox overhead and should not be read as evidence
that 0.3.0b1 is faster. The microbenchmarks and the startup probe, which use
the same script and alternate versions, are the more reliable signals for
CmdMox's own cost.

Before and after standalone full-suite timings showed the same variability:
baseline three runs were 43.60, 45.74 and 43.06 s (median 43.60 s), and an
initial post-upgrade three-run sample was 50.81, 45.40 and 65.93 s; these were
not used for the comparison because the host load changed between and during
runs.

Peak RSS values came from `resource.getrusage(RUSAGE_CHILDREN).ru_maxrss`,
which is the maximum observed across all child processes over the lifetime of
the benchmark process, not the peak of an individual run. Because that value
never decreases within the process, it is a cumulative upper bound that depends
on sample order. The recorded values therefore do not support a per-version
memory comparison or any memory-regression conclusion; a per-run peak-memory
measurement was not collected.

### Regression investigation

The material regression is per-invocation shim latency. The evidence points to
startup and import cost rather than controller lifecycle or IPC response
handling:

- Controller lifecycle increased by only ~0.23 ms per cycle.
- Stopping the shim before IPC still showed ~73.6 ms extra latency.
- `-X importtime` profiles show additional import work in the controller
  import chain on 0.3.0b1 and a module-level `uuid` import in the shim.
- A new upstream issue, [#538](https://github.com/leynos/cmd-mox/issues/538),
  records the measurements, the minimal reproduction and the likely import
  areas. No local workaround was introduced for the startup regression;
  changing the shim or patching CmdMox would violate the public-API and
  no-private-patch constraints.

### Variability and limitations

- **Shared host.** The host was heavily loaded by other work; load average
  varied from roughly 20 to 44. Absolute timings are therefore noisy, and small
  differences should not be treated as precise.
- **Interleaving, not isolation.** Alternating versions improves fairness but
  does not eliminate cross-run cache warming, CPU frequency changes or
  background process interference. No CPU pinning, cgroup isolation or idle
  host was available.
- **Separate environments.** Baseline and candidate used distinct `.venv`
  directories (required for different CmdMox versions). They used the same
  Python build and the same dependency versions otherwise; only CmdMox changed.
  Bytecode caches were not deliberately pre-warmed in either.
- **Linux only.** All measurements were on Linux with Unix-domain sockets and
  Python 3.15.2 free-threaded. Linux is the only supported platform for this
  repository's documented workflows, tests and maintenance gates; macOS and
  Windows are explicitly unsupported, so their runtime behaviour and named
  pipes were not benchmarked. Python 3.12 runtime behaviour and other Python
  versions were not benchmarked.
- **Serial execution.** `pytest-xdist` is not a dependency and was not
  installed or measured. Worker-scoped shims and parallel flake rate remain
  unverified.
- **Flake rate.** No test failures were observed in the recorded Linux runs:
  all 323 full-suite tests and all 27 target tests passed on every recorded
  repetition. macOS and Windows are unsupported platforms whose flake rate was
  not measured, so it is not claimed as zero.
- **Benchmark fidelity.** The microbenchmark measures a stub response and an
  error-path mock response, not every real-world handler shape. It does not
  measure large stdin payloads, passthrough commands, or long-lived concurrent
  servers.
- **Baseline malformed-JSON output.** The 0.2.0 server emitted repeated
  malformed-JSON tracebacks in some runs; those tracebacks may have added
  stderr and CPU cost to 0.2.0 runs, making the aggregate comparison less
  favourable to 0.2.0 than a clean baseline would be. This does not affect the
  successful shim and startup probes, which both emitted normal responses.

## Upstream recommendations

*Table 4: Actionable upstream findings.*

| Finding                                                           | Evidence and affected area                                                                                                                                                                                                                                                                                                                                                                                                | Minimal reproduction and impact                                                                                                                                                                                                                              | Priority and proposed direction                                                                                                                                                                                                                    | Upstream issue                                                                                                                                                               |
| ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Shim startup latency regression                                   | 90.11→144.95 ms successful call; 88.17→144.68 ms error call; startup-to-error 122.24→195.86 ms; `-X importtime` import growth. Affects `cmd_mox/shim.py` and the `cmd_mox`/controller import graph.                                                                                                                                                                                                                       | Minimal snippet in #538: stub `cmd-mox-bench`, 20 `subprocess.run` calls, compare environments with 0.2.0 and 0.3.0b1. Impact: ~55–75 ms of avoidable latency per mocked command invocation in any downstream suite.                                         | Medium (P2). Reduce shim import cost, for example by lazily importing controller-only diagnostic and redaction modules or trimming the shim import surface, without weakening diagnostics. Add a startup/import regression benchmark.              | [#538](https://github.com/leynos/cmd-mox/issues/538)                                                                                                                         |
| Python 3.12 shim failure from module shadowing                    | `shim.py:15` imports `uuid` before `bootstrap_shim_path()`; with Python 3.12, stdlib `uuid` imports `platform`, which resolves to `cmd_mox/platform.py`; `AttributeError: module 'platform' has no attribute 'system'`. Supported `make test` on Python 3.12.13 failed 9 of 323 (baseline 0.2.0 passed 323 of 323); `PYTHONSAFEPATH=1` passes 323 of 323. Affects `cmd_mox/shim.py`, `_shim_bootstrap.py`, `platform.py`. | Run a symlinked shim (or the full suite via the uv gate) with Python 3.12.13; see [downstream comment](https://github.com/leynos/cmd-mox/issues/425#issuecomment-7829017320). Impact: shim invocations fail before IPC when the shim runs under Python 3.12. | High (P1) for Python 3.12 adopters. Drop the script directory from `sys.path` before any package import or run via `python -m cmd_mox.shim`; move `uuid` below bootstrap; rename `platform.py` or avoid the collision; add a 3.12 regression test. | [#425](https://github.com/leynos/cmd-mox/issues/425)                                                                                                                         |
| Documentation: shim requires working `python3` on caller's `PATH` | Users' guide's absolute-path recipe and troubleshooting section; downstream direct invocation resolved `/usr/bin/python3` 3.12.15 and failed 9 of 27 tests.                                                                                                                                                                                                                                                               | Caller that builds a child `PATH` containing shims but not a usable interpreter; see #535 and the downstream comment. Impact: opaque failure before any CmdMox diagnostic.                                                                                   | Medium (P2). Document the shebang, the `PATH` requirement and how to point at `sys.executable` when controlling `PATH`; add a troubleshooting entry for import tracebacks before IPC.                                                              | [#535](https://github.com/leynos/cmd-mox/issues/535)                                                                                                                         |
| Users' guide contradictions and example wording                   | Three passages contradict other sections; record/replay fallback wording, "every example" claim, second-person heading. Affects `docs/users-guide.md`; downstream users relying on record/replay could be misled.                                                                                                                                                                                                         | Read the guide at `v0.3.0-beta1` against itself; see #536. Impact: documentation confusion rather than a runtime defect.                                                                                                                                     | Low/Medium (P3) documentation. Apply the clarifications in #537 or equivalent and check cross-references.                                                                                                                                          | [#536](https://github.com/leynos/cmd-mox/issues/536), [#537](https://github.com/leynos/cmd-mox/pull/537)                                                                     |
| Public import examples use `cmd_mox.ipc`                          | Users' guide uses `from cmd_mox.ipc import Invocation` in multiple examples while `Invocation` is in `cmd_mox.__all__`; downstream policy requested top-level imports.                                                                                                                                                                                                                                                    | Compare examples in `docs/users-guide.md` with `cmd_mox/__init__.py`. Impact: adopters following a strict public-package rule must discover the top-level export themselves.                                                                                 | Low (P3) documentation. Prefer `from cmd_mox import Invocation` in examples and note the `cmd_mox.ipc` compatibility path once.                                                                                                                    | Related to [#536](https://github.com/leynos/cmd-mox/issues/536), [#537](https://github.com/leynos/cmd-mox/pull/537) and [#415](https://github.com/leynos/cmd-mox/issues/415) |
| Runnable guide examples leave stdin open                          | `docs/users-guide.md` and `docs/v0-3-0-migration-guide.md` contain `subprocess.run(...)` shim examples without `stdin=DEVNULL` or `input=...`.                                                                                                                                                                                                                                                                            | Copy the "Write a first test" example into a test run with an open input pipe. Impact: copied example fails after the 0.3 stdin timeout instead of working as documented.                                                                                    | Low/Medium (P3) documentation. Pass `stdin=subprocess.DEVNULL` or `input=...` in runnable shim examples and add a note near the first test.                                                                                                        | [#539](https://github.com/leynos/cmd-mox/issues/539)                                                                                                                         |

Additional notes:

- **No duplicate issues were raised.** Searches for existing performance,
  startup, latency, import and shim issues found no focused report for the shim
  startup regression before #538 was opened. The Python 3.12 shadowing and
  `python3` on `PATH` issues already existed as #425 and #535, so supporting
  downstream evidence was added as comments rather than new issues.
- **Positive upstream findings.** Malformed JSON on the server no longer
  produces traceback noise in 0.3.0b1; the structured diagnostic output with
  `Expected`, `Actual`, `Reason` and call counts is easier to read; count
  validation and verified spy counts behave as documented; and the migration
  guide's tested examples are directly usable.
- **Proposed focus for 0.3.0 final or beta 2.** The shim startup cost and the
  Python 3.12 bootstrap ordering are the two findings with the clearest
  practical impact for downstream adoption. Fixing them would improve both
  performance and cross-version reliability without requiring downstream
  mitigations. The documentation fixes are small and can follow in the same
  release notes.

## Recommendations for this repository

- Keep the Makefile/uv-gate test workflow as the documented way to run tests.
  The `test` recipe sets `PYTHONSAFEPATH=1` for upstream #425; a direct
  `.venv/bin/pytest` invocation on Python 3.12 requires `PYTHONSAFEPATH=1` and
  `.venv/bin` first on `PATH`. Remove the setting and re-verify on Python 3.12
  once #425 is fixed.
- Re-run the vendoring tool and release-verification procedure when CmdMox
  publishes a later beta or final 0.3.0 release; do not hand-edit the vendored
  guides.
- Re-run the interleaved performance probes after upstream #538 is addressed,
  using the same workloads and disclosed limitations, to confirm the shim
  startup regression is resolved.

## References

- [Adoption issue #26](https://github.com/leynos/df12-documentation-skills/issues/26)
- [CmdMox adoption record](../cmd-mox-adoption.md)
- [CmdMox user's guide (vendored)](../cmd-mox-users-guide.md)
- [CmdMox v0.3.0 migration guide (vendored)](../cmd-mox-v0-3-0-migration-guide.md)
- [Raw performance and mutation evidence](../validation/2026-12-18-cmd-mox-adoption/README.md)
- [CmdMox release v0.3.0-beta1](https://github.com/leynos/cmd-mox/releases/tag/v0.3.0-beta1)
- [CmdMox #425: platform module shadows stdlib](https://github.com/leynos/cmd-mox/issues/425)
- [CmdMox #535: document python3 on PATH](https://github.com/leynos/cmd-mox/issues/535)
- [CmdMox #536: users' guide contradictions](https://github.com/leynos/cmd-mox/issues/536)
- [CmdMox #537: clarify replay and tested examples](https://github.com/leynos/cmd-mox/pull/537)
- [CmdMox #538: shim startup regression](https://github.com/leynos/cmd-mox/issues/538)
- [CmdMox #539: runnable guide examples close stdin](https://github.com/leynos/cmd-mox/issues/539)
