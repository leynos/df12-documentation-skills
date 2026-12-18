# CmdMox adoption record

*Repository-owned provenance, migration scope and test guidance for the CmdMox
dependency.*

This record accompanies the vendored upstream
[CmdMox user's guide](cmd-mox-users-guide.md) and
[v0.3.0 migration guide](cmd-mox-v0-3-0-migration-guide.md). It records how
CmdMox v0.3.0-beta1 was verified, vendored and adopted for this repository, how
existing uses map onto the migration guide, which real-process commands were
intentionally left unmocked, and which checks were run. The candid evaluation
of the library and the adoption process is in the
[adoption postmortem](postmortems/cmd-mox-v0-3-0-beta1-adoption.md).

The upstream guides are generated imports. They must not be edited by hand;
repository-specific guidance belongs in this document or in the
[developers' guide](developers-guide.md). When copying examples from the
vendored guides, close standard input (`stdin=subprocess.DEVNULL`) for shim
subprocess calls that would otherwise inherit it, meaning they supply neither a
non-`None` `input=...` value nor an explicit `stdin=` stream. Keep `input=...`
or an explicit stream where supplied; `input=None` creates no pipe and still
inherits stdin. CmdMox 0.3 bounds shim stdin capture, so an inherited open
input stream otherwise fails after the stdin timeout (upstream #539). On Python
3.12, set `PYTHONSAFEPATH=1` (as `make test` does) so a symlinked shim does not
resolve `cmd_mox/platform.py` instead of the standard library (upstream #425).

## Pinned release and provenance

The development dependency is pinned as `cmd-mox==0.3.0b1` in
[`pyproject.toml`](../pyproject.toml), and [`uv.lock`](../uv.lock) resolves
that exact release. The release was verified from two independent sources
before adoption.

*Table 1: CmdMox v0.3.0-beta1 release verification.*

| Item                      | Verified value                                                                                                                    |
| ------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| PyPI distribution         | `cmd-mox==0.3.0b1`, released 2026-12-11                                                                                           |
| PyPI Python requirement   | `Requires-Python: >=3.12`                                                                                                         |
| GitHub release tag        | `v0.3.0-beta1`, published 2026-12-11T05:00:10Z                                                                                    |
| Annotated tag object SHA  | `13cb0274cc9f9d82612daf09a2e3c012d2193427`                                                                                        |
| Tag target commit SHA     | `8eca9687054742ea6f33c22a45b05e8d8ad578cd`                                                                                        |
| Tag target commit subject | `Audit and test the user-facing docs for 0.3.0 (#392)`                                                                            |
| Tag target commit date    | 2026-12-11T04:58:08Z                                                                                                              |
| Attestation bundle        | `cmd-mox-v0.3.0-beta1-run48717191309-1.sigstore.json`, SHA-256 `aee07159eb65cef23e176f8b46019dc965f2c4ab23189f38ce4f3330fd0ced4f` |
| Attestation verification  | `gh attestation verify` exited 0 for both the wheel and the sdist against `leynos/cmd-mox`                                        |

The Git tag was resolved independently with `git rev-parse` against a fresh
upstream checkout and compared with the GitHub release metadata. The annotated
tag object dereferences to the commit above; the wheel and sdist GitHub release
assets carry the same digests, sizes and upload times as the PyPI files.

*Table 2: Published CmdMox v0.3.0b1 artifacts.*

| Artifact                                              | Size (bytes) | SHA-256                                                            |
| ----------------------------------------------------- | ------------ | ------------------------------------------------------------------ |
| `cmd_mox-0.3.0b1-py3-none-any.whl`                    | 541,858      | `1664ea3d03bf6ea39a6214dd9f3dd8fffedaff408b744c92b22e6de88c9783fc` |
| `cmd_mox-0.3.0b1.tar.gz`                              | 607,816      | `dd0df8ac02e60fe1f39240be195367b8d60a5b76407a102c64ef32c3f090f535` |
| `cmd-mox-v0.3.0-beta1-run48717191309-1.sigstore.json` | 10,742       | `aee07159eb65cef23e176f8b46019dc965f2c4ab23189f38ce4f3330fd0ced4f` |

The extracted sdist and wheel each contain 170 `cmd_mox` files and are
byte-for-byte identical to each other. The tag checkout contains 177 package
files: the same 170 files plus seven test-only artefacts that packaging omits
(six `.ambr` snapshots under `cmd_mox/unittests/__snapshots__` and
`cmd_mox/unittests/data/replay_golden_v1.json`). No shared file differs between
the tag checkout and either distribution. The release was installed from PyPI;
no Git-pinned or unreleased checkout was used as the dependency.

## Vendored guides

The two guides were imported from the verified tag commit with the
documentation-vendoring tool in
[`leynos/agent-helper-scripts`](https://github.com/leynos/agent-helper-scripts).

- Tool script: `scripts/vendor_tagged_guides_cli.py`.
- Tool repository revision: `170c087825e98aae753c671ecee79a262264aa64`
  (2026-12-16, `Clarify ADR supersession and fix the Rust environment example`).
- Upstream source checkout: a clean checkout at
  `8eca9687054742ea6f33c22a45b05e8d8ad578cd`, verified independently of the
  tool with `git rev-parse 'v0.3.0-beta1^{commit}'` and `git show-ref`.

The invocation used from the repository root, with paths adjusted to the local
checkouts, was:

```bash
uv run --script \
    /home/leynos/git/agent-helper-scripts/scripts/vendor_tagged_guides_cli.py \
    --tag v0.3.0-beta1 \
    --repository leynos/cmd-mox \
    --source /tmp/issue26-prereq/cmd-mox/docs \
    --output docs \
    --map users-guide.md=cmd-mox-users-guide.md \
    --map v0-3-0-migration-guide.md=cmd-mox-v0-3-0-migration-guide.md
```

The generated guides are recorded in Table 3. Both carry the generated
provenance notice naming the tag, source URL and `do not edit` instruction.

*Table 3: Vendored upstream guides.*

| Local file                               | Upstream file                    | Lines | SHA-256                                                            |
| ---------------------------------------- | -------------------------------- | ----- | ------------------------------------------------------------------ |
| `docs/cmd-mox-users-guide.md`            | `docs/users-guide.md`            | 1,683 | `9028f06dab8f3fd256bbfb58011705fa3ea0fb94b6e4f354ed22905ad4fa7416` |
| `docs/cmd-mox-v0-3-0-migration-guide.md` | `docs/v0-3-0-migration-guide.md` | 724   | `c85f695dc31c91ccb20c82fee6f15dde3063078181f146b887c318ea77d1c894` |

Verification of the generated output:

- All 34 `tested-example` and `illustrative-example` markers and their matching
  fenced blocks in the user's guide are present and byte-identical to the
  upstream source. The migration guide retains all 15 markers and blocks.
- Cross-guide links resolve to the local vendored file and preserve their
  fragments. Other relative links were rewritten to revision-pinned URLs under
  the `v0.3.0-beta1` path; no unpinned repository-relative link remains.
- Re-running the same tool into a temporary output directory reproduced both
  files byte for byte, with identical SHA-256 digests and an empty `diff`.
- `markdownlint-cli2` reported zero issues for both guides.
  `mdtablefix --check` reported all 43 Markdown files unchanged, and `nixie`
  validated all Mermaid diagrams.

## Baseline

The baseline was recorded before any tracked change was made.

- Repository revision: `2aa55237cdb7c81b1056a15dffff36260d9a28bd`
  (`Re-vendor uv_gate 0.2.4 (DF12-90) (#25)`).
- Baseline dependency resolution: `cmd-mox` was unconstrained in
  `pyproject.toml` and `uv.lock` resolved `0.2.0`; all other locked
  dependencies were unchanged by the upgrade.
- Direct development tools and relevant versions: Python `3.15.2` (uv-managed
  free-threaded build), `uv 0.13.2`, `pytest 9.1.1`, `hypothesis 6.165.2`,
  `pytest-bdd 8.1.0`, `pytest-timeout 2.4.0`, `cmd-mox 0.2.0`, `ruff 0.16.2`,
  `ty 0.0.56`, `interrogate 1.7.0`, `yamllint 1.38.0`, `skills-ref 0.1.0`,
  `pyyaml 6.0.3`, `parse 1.22.1`, `gherkin-official 29.0.0`, `mdtablefix 0.6.1`,
  `markdownlint-cli2 0.23.2` (markdownlint `0.41.1`), and `nixie` 1.1.0.
- Environment: Rocky Linux 10.2, kernel
  `6.12.0-211.62.1.el10_2.x86_64`, 24 logical CPUs reported by `nproc`, on a
  shared host whose background load varied during the measurements.
- Baseline gates: `make check-fmt` (41 Markdown files unchanged), `make lint`,
  `make typecheck`, and `make test` all passed; `make test` reported 323 passed
  in 56.84 s. The two CmdMox target modules passed 27 tests in 8.82 s through
  the uv gate.

The detailed baseline and post-upgrade performance measurements, including raw
repetitions, are recorded in the
[postmortem](postmortems/cmd-mox-v0-3-0-beta1-adoption.md#performance).

## CmdMox usage inventory

CmdMox is used by two test modules. No production code imports CmdMox. The
inventory was taken at the baseline revision and confirmed after the upgrade.

*Table 4: CmdMox usage by test module.*

| Module                                 | Controller management                                                                                   | Doubles and matching                                                                                                                                                   | Handlers and assertions                                                                                                        |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `tests/test_documented_workflows.py`   | `cmd_mox` fixture with `@pytest.mark.cmd_mox(auto_lifecycle=False)`; explicit `replay()` and `verify()` | `mock("mktemp").with_args("-d").returns(...)`; `mock("git" or "gh").runs(...)` with `.times(4)` or `.times(1)`                                                         | `runs(_external_response)` reads `invocation.args` and returns a `(stdout, stderr, exit_code)` tuple; asserts on `invocations` |
| `tests/test_temporary_file_cleanup.py` | `cmd_mox` fixture with `@pytest.mark.cmd_mox(auto_lifecycle=False)`; explicit `replay()` and `verify()` | PR empty case: `mock("unlink").times(0)` and `mock("rmdir").times(0)`. Commit empty case: `stub("unlink").returns(...)` and `mock("rmdir").with_args("").returns(...)` | No handlers; verifies call counts and exit status                                                                              |

Additional usage facts:

- **Double kinds.** Mocks and stubs are used; no spies are used. No
  passthrough, ordering toggles (`in_order()` or `any_order()`), environment
  matching (`with_env()`), standard-input matching (`with_stdin()`), or
  assertions on CmdMox diagnostic text are used.
- **Imports.** Both modules import `CmdMox` and `Invocation` from the public
  `cmd_mox` package under `TYPE_CHECKING`. The pytest entry point is the
  documented `pytest_plugins = ("cmd_mox.pytest_plugin",)` setting. No
  `cmd_mox` private or moved modules are imported.
- **Marker registration.** `pyproject.toml` registers the `cmd_mox` marker
  with both `auto_lifecycle` and `fail_fast` options; the tests pass
  `auto_lifecycle=False` to it. The 0.3.0b1 plugin also registers its marker
  signature.
- **Platform assumptions.** Linux is the only supported platform for the
  documented workflows, tests and maintenance gates; macOS and Windows are
  explicitly unsupported (see
  [Supported platform](developers-guide.md#supported-platform)). Both modules
  require a POSIX shell (`sh`) to run the documented shell text, and the
  workflow tests use POSIX `mktemp`, `unlink` and `rmdir`; no macOS or Windows
  test result is claimed. The suite is exercised on Linux with Unix-domain
  sockets. CmdMox supports both Unix-domain sockets and Windows named pipes; no
  repository-specific CmdMox configuration chooses between them.
- **Parallel execution.** The repository declares no `pytest-xdist`
  dependency and does not run tests in parallel. CmdMox's 0.3.0b1 worker
  scoping was not exercised.

## Migration guide assessment

Every section of the upstream
[v0.2.0 to v0.3.0 migration guide](cmd-mox-v0-3-0-migration-guide.md) was
checked against the repository. Table 5 records the outcome. "Unaffected" means
the repository does not use the affected facility; "Reviewed" means a relevant
use exists and was confirmed to remain correct; "Applied" means a change was
made.

*Table 5: Migration guide sections mapped to repository usage.*

| Section | Topic                                            | Outcome and evidence                                                                                                                                                                                                                                                                                                                                        |
| ------- | ------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1       | Python 3.12 or newer                             | Unaffected. `pyproject.toml` already has `requires-python = ">=3.12"`; the measured environment is Python 3.15.2.                                                                                                                                                                                                                                           |
| 2       | One argument expectation per double              | Unaffected. No double calls `with_args()` or `with_matching_args()` more than once. Multiple git/gh calls are dispatched by the `runs()` handler.                                                                                                                                                                                                           |
| 3       | `with_matching_args()` values                    | Unaffected. `with_matching_args()` is not used; only literal `with_args()` values are used.                                                                                                                                                                                                                                                                 |
| 4       | Counts and spy counts                            | Reviewed. All counts are non-negative integers (`times(4)`, `times(1)` and `times(0)`); no spies are configured. Mutations that invoke `unlink` or `rmdir` in the PR empty case fail `times(0)` with `UnexpectedCommandError` (`expected calls=0`, observed 1) under both 0.2.0 and 0.3.0b1.                                                                |
| 5       | Ordering toggles                                 | Unaffected. Neither `in_order()` nor `any_order()` is used.                                                                                                                                                                                                                                                                                                 |
| 6       | `CommandDouble` as a plain class                 | Unaffected. No spy assertions, ad hoc attributes, or weak references are used.                                                                                                                                                                                                                                                                              |
| 7       | `with_env()` values from the invocation          | Unaffected. The handler reads only `invocation.args`; `with_env()` is not used.                                                                                                                                                                                                                                                                             |
| 8       | Close standard input before waiting              | Applied. Both shell-running helper calls now pass `stdin=subprocess.DEVNULL` (`tests/test_documented_workflows.py` and `tests/test_temporary_file_cleanup.py`). This follows the migration guide's tested example and prevents a 0.3.0b1 shim from waiting on an inherited open input stream.                                                               |
| 9       | IPC wire payloads                                | Unaffected. The repository does not build or parse IPC payloads.                                                                                                                                                                                                                                                                                            |
| 10      | Passthrough handler errors                       | Unaffected. No custom IPC server or passthrough handler is configured.                                                                                                                                                                                                                                                                                      |
| 11      | Diagnostic text                                  | Reviewed. No test asserts CmdMox diagnostic text or masks values, so the change from `***` to `<redacted>` has no effect. Verification failures observed during mutation checks use the 0.3.0b1 format.                                                                                                                                                     |
| 12      | Moved internal names                             | Applied for the public import contract. `from cmd_mox.ipc import Invocation` became `from cmd_mox import CmdMox, Invocation`, using the public `cmd_mox` export. No private modules are imported. The guide notes that `cmd_mox.ipc` re-exports remain importable; the top-level import was chosen to keep the test suite on the documented public surface. |
| 13      | IPC message and client limits                    | Unaffected. No custom IPC clients, large messages, or large numbers of simultaneous shims are used.                                                                                                                                                                                                                                                         |
| 14      | `create_shims` instead of `create_shim_symlinks` | Unaffected. The repository does not call either shim-creation API directly.                                                                                                                                                                                                                                                                                 |
| 15      | Platform override                                | Unaffected. `CMD_MOX_PLATFORM_OVERRIDE` and the `platform=` argument are not used.                                                                                                                                                                                                                                                                          |
| 16      | Fixture versions and validation                  | Unaffected. Record/replay fixtures are not used.                                                                                                                                                                                                                                                                                                            |
| 17      | Fixture encoding and durability                  | Unaffected. Record/replay fixtures are not used.                                                                                                                                                                                                                                                                                                            |
| 18      | Re-record fixtures captured from the host        | Unaffected. Record/replay fixtures are not used.                                                                                                                                                                                                                                                                                                            |
| 19      | Recording durations                              | Unaffected. Record/replay fixtures are not used.                                                                                                                                                                                                                                                                                                            |
| 20      | Recording sessions                               | Unaffected. `RecordingSession` is not used.                                                                                                                                                                                                                                                                                                                 |

No migration section exposed a missing CmdMox capability, and no section was
blocked.

## Real-process and unmocked command classification

Every `subprocess` site in the repository, and every external command the
CmdMox-covered tests run, was classified. Table 6 records the decisions. A
deliberately real process is not a gap in CmdMox coverage.

*Table 6: External command classification.*

| Command or site                                                                                                | Classification        | Justification                                                                                                                                                                                                                         |
| -------------------------------------------------------------------------------------------------------------- | --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `mktemp`, `git`, `gh` in `tests/test_documented_workflows.py`                                                  | Covered by CmdMox     | The test extracts the exact shell workflow from the skill documentation and verifies the external command contract (arguments, count, artefact path, exit status). CmdMox mocks supply deterministic responses.                       |
| `unlink`, `rmdir` in `test_cleanup_scope_for_empty_directory_value` (`tests/test_temporary_file_cleanup.py`)   | Covered by CmdMox     | The empty directory value is unsafe to expand on the host. The commit case uses a `stub` and a `mock` with an expected empty argument; the PR case uses zero-count mocks so any invocation fails verification.                        |
| `sh` in `_find_posix_shell()` calls in both CmdMox test modules                                                | Deliberately real     | The tests execute the exact documented POSIX shell blocks and cleanup functions to verify shell syntax, quoting, redirection, `set -eu` and `EXIT` trap behaviour. Mocking the shell would remove the behaviour under test.           |
| `unlink` and `rmdir` in bounded, property and BDD cleanup tests in `tests/test_temporary_file_cleanup.py`      | Deliberately real     | These tests verify operating-system filesystem effects: only the known artefact is removed, sentinels survive, and `rmdir` fails for non-empty directories. Using CmdMox to assert filesystem changes would be circular verification. |
| `make` in `tests/test_skill_manifests.py`, `tests/test_interrogate_gate.py` and `tests/test_uv_gate_wiring.py` | Deliberately unmocked | These tests verify actual Makefile targets, prerequisites and wiring. Mocking `make` would remove the contract under test.                                                                                                            |
| `git ls-files` in `tests/test_interrogate_gate.py`                                                             | Deliberately unmocked | The test exercises the docstring gate against the real tracked-file set in the repository. A mock would not detect a tracking or path-selection regression.                                                                           |
| `sys.executable scripts/check_workflow_boundary.py` in `tests/test_workflow_boundary_contract.py`              | Deliberately unmocked | The test invokes the real validator script to verify command-line parsing, diagnostics and exit status. Mocking the interpreter process would not exercise those paths.                                                               |
| `subprocess.Popen` in `scripts/uv_gate.py` at lines 448 and 580 (production code)                              | Deliberately real     | `scripts/uv_gate.py` is a byte-for-byte vendored process wrapper around `uv`; launching `uv` is its purpose and the file is not edited in place. The wrapper is exercised by the repository gates and wiring tests.                   |

No Cuprum or plumbum calls were found. No other `subprocess` or `Popen` call
sites exist in `tests/` or `scripts/`.

## Applied changes

The tracked source change is deliberately small:

- `pyproject.toml`: the development dependency changed from `"cmd-mox"` to
  `"cmd-mox==0.3.0b1"`, and the `cmd_mox` marker declaration was updated to
  name the new `fail_fast` option.
- `uv.lock`: regenerated with `uv lock`; `cmd-mox` moved from 0.2.0 to
  0.3.0b1, with the new wheel and sdist hashes, sizes and upload times, and the
  dependency specifier recorded as `==0.3.0b1`.
- `tests/test_documented_workflows.py`: public import consolidation and
  `stdin=subprocess.DEVNULL` on the shell workflow subprocess.
- `tests/test_temporary_file_cleanup.py`: `stdin=subprocess.DEVNULL` on the
  cleanup-function subprocess used by the CmdMox-covered test.
- `Makefile`: the `test` recipe sets `PYTHONSAFEPATH=1` before the uv-gate
  invocation. CmdMox 0.3.0b1's shim imports `uuid` before it removes its script
  directory from `sys.path`, so on Python 3.12 a symlinked shim can import
  `cmd_mox/platform.py` as the standard library `platform` module (upstream
  #425). This standard CPython setting prevents the shadowing without patching
  or wrapping CmdMox; it can be removed once #425 is fixed.

No helpers were added or removed, no CmdMox wrapper, patch, private API use or
reimplementation was introduced, and no production code changed. The `test`
recipe's `PYTHONSAFEPATH=1` setting is an interpreter option mitigating
upstream #425 and is documented under
[Upstream findings and limitations](#upstream-findings-and-limitations). The
test-support diff is three insertions and two deletions (net one line) across
the two test modules. Full before-and-after snippets are in the
[postmortem](postmortems/cmd-mox-v0-3-0-beta1-adoption.md#api-ergonomics).

## Verification evidence

The repository gates were run from the supported Makefile entry points:

```bash
make check-fmt
make lint
make typecheck
make test
```

- Baseline: all four gates passed; `make test` reported 323 passed in 56.84 s.
- After adoption: all four gates passed; `make test` reported 323 passed.
  The two CmdMox target modules passed all 27 tests, both unmodified on 0.3.0b1
  (27 passed in 6.17 s) and after the migration edits (27 passed in 5.29 s in
  the recorded targeted uv-gate run).
- Supported Python floor: `pyproject.toml` declares
  `requires-python = ">=3.12"`. Running `make test` with Python 3.12.13
  (`UV_PYTHON` pointing at the CPython 3.12 interpreter) failed 9 of 323 tests
  on 0.3.0b1 before the Makefile mitigation: the eight
  `test_documented_workflow_cleans_temporary_files` parametrizations and
  `test_cleanup_scope_for_empty_directory_value[commit]`, all with
  `UnfulfilledExpectationError` (9 failed, 314 passed in 29.03 s). Baseline
  0.2.0 passed 323 of 323 on the same interpreter (35.72 s). With the `test`
  recipe's `PYTHONSAFEPATH=1`, 0.3.0b1 passed 323 of 323 on Python 3.12.13
  (37.04 s). This is upstream issue
  [#425](https://github.com/leynos/cmd-mox/issues/425); see
  [Direct invocation caveat](#direct-invocation-caveat).
- Repeated runs for stability: all interleaved and standalone runs of the
  target modules and full suite passed; no test failure was observed in the
  recorded Linux runs. macOS and Windows are unsupported platforms, so their
  flake rate was not measured; see the postmortem's limitations.

### Failure-detection (mutation) checks

Representative mutations were applied temporarily to the code or expectations
under test and reverted after each run. Both the baseline and the upgraded
suite exited non-zero with the expected CmdMox verification error. The checks
were reproduced on 18 December 2026 on baseline 0.2.0 at `2aa5523` and
candidate 0.3.0b1 at `e3111a2` using `env -i` with a minimal environment, with
the exact commands, exit statuses, raw pytest output and restoration evidence
recorded in the
[validation mutation evidence](validation/2026-12-18-cmd-mox-adoption/README.md#failure-detection-mutation-checks).

*Table 7: Mutation checks before and after the upgrade.*

| Mutation                                                           | Expected CmdMox failure                                                                                             | Baseline 0.2.0 result                             | Upgraded 0.3.0b1 result                           |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- | ------------------------------------------------- |
| Remove the `git status --short` preflight from the commit workflow | `UnfulfilledExpectationError` (`expected calls=4`, observed 3)                                                      | Exit 1; 4 failed, 4 passed in the workflow module | Exit 1; 4 failed, 4 passed in the workflow module |
| Add an extra `git` call beyond the expected count                  | `UnexpectedCommandError` (`expected calls=4`, observed 5)                                                           | Exit 1; targeted `success-commit` case failed     | Exit 1; targeted `success-commit` case failed     |
| Change `mktemp -d` to `mktemp -d -t extra`                         | `UnexpectedCommandError` (`Expected: mktemp('-d')`, `Actual: mktemp('-d', '-t', 'extra')`, reason arguments differ) | Exit 1; targeted `success-commit` case failed     | Exit 1; targeted `success-commit` case failed     |
| Invoke `unlink` in the PR empty-directory case                     | `UnexpectedCommandError` from the `times(0)` mock (`expected calls=0`, observed 1)                                  | Exit 1; targeted `pr` case failed                 | Exit 1; targeted `pr` case failed                 |
| Invoke `rmdir` in the PR empty-directory case                      | `UnexpectedCommandError` from the `times(0)` mock (`expected calls=0`, observed 1)                                  | Exit 1; targeted `pr` case failed                 | Exit 1; targeted `pr` case failed                 |

The upgraded failure output is cleaner than the baseline output in the same
checks: the reproduced baseline `missing commit preflight` module run emitted
four `IPC received malformed JSON` tracebacks in 26,785 bytes of output, while
the upgraded module run emitted none in 23,388 bytes. The other four baseline
runs each emitted one such traceback and the upgraded runs none. A separate
earlier benchmark run produced 89 malformed-JSON tracebacks (95,675 bytes) from
0.2.0 and none from 0.3.0b1. This is a positive diagnostic improvement from the
new server-side guard.

### Direct invocation caveat

The supported repository gates pass under both the default Python 3.15.2
environment and, with the Makefile mitigation, Python 3.12.13. The underlying
upstream defect is still present. CmdMox 0.3.0b1's shim starts with a
module-scope `import uuid` before its bootstrap removes the script directory
from `sys.path`. When a symlinked shim runs under Python 3.12, stdlib `uuid`
imports `platform`, which resolves to `cmd_mox/platform.py` and fails with
`AttributeError: module 'platform' has no attribute 'system'`.

- Default `make test` (Python 3.15.2 via the uv gate): 323 of 323 passed.
- `make test` on Python 3.12.13 before the Makefile mitigation: 9 failed, 314
  passed with `UnfulfilledExpectationError`; 0.2.0 passed 323 of 323 under the
  same interpreter.
- `make test` on Python 3.12.13 with the recipe's `PYTHONSAFEPATH=1`: 323 of
  323 passed.
- Invoking `.venv/bin/pytest` directly without `.venv/bin` on `PATH` resolved
  the shim shebang `#!/usr/bin/env python3` to `/usr/bin/python3` 3.12.15 and
  failed 9 of 27 target tests with `UnfulfilledExpectationError`, while 0.2.0
  passed all 27 under the same direct command.

The upstream defect is tracked in CmdMox issues
[#425](https://github.com/leynos/cmd-mox/issues/425) and
[#535](https://github.com/leynos/cmd-mox/issues/535), with the downstream
reproduction linked in comments. The `test` recipe's `PYTHONSAFEPATH=1` avoids
the shadowing by keeping the shim script directory off `sys.path`; it does not
patch or wrap CmdMox, and the repository does not weaken its tests. The
documented workflow remains the Makefile gate sequence above. Direct test
invocation requires `.venv/bin` first on `PATH`; on Python 3.12 it also requires
`PYTHONSAFEPATH=1`.

## Performance summary

Full methodology, raw results, variability and limitations are recorded in the
[postmortem](postmortems/cmd-mox-v0-3-0-beta1-adoption.md#performance). The
headline measurement is a material per-invocation shim regression: in four
interleaved rounds, median shim latency rose from 90.11 ms on 0.2.0 to 144.95
ms on 0.3.0b1 for a successful stub call (+54.84 ms, +61%), and from 88.17 ms
to 144.68 ms for an error-path mock call. Controller lifecycle time rose from
1.07 ms to 1.30 ms per cycle. Aggregate test-suite timings were dominated by
shared-host variability and did not show a consistent direction. The
`maxrss_kib` column in the raw pytest records is a cumulative `RUSAGE_CHILDREN`
high-water mark, not per-run peak memory, so it does not support a memory
comparison. The startup-regression investigation was raised upstream as
[#538](https://github.com/leynos/cmd-mox/issues/538).

## Upstream findings and limitations

- [#538](https://github.com/leynos/cmd-mox/issues/538) (new): investigate
  the roughly 55 ms per-invocation shim startup regression between 0.2.0 and
  0.3.0b1.
- [#425](https://github.com/leynos/cmd-mox/issues/425) (existing, open):
  remove the `cmd_mox/platform.py` standard-library shadowing that breaks
  Python 3.12 shim bootstrap; downstream reproduction added in
  [this comment](https://github.com/leynos/cmd-mox/issues/425#issuecomment-7827617531)
  and supported-gate `PYTHONSAFEPATH=1` evidence in
  [this comment](https://github.com/leynos/cmd-mox/issues/425#issuecomment-7829017320).
- [#535](https://github.com/leynos/cmd-mox/issues/535) (existing, open):
  document that a shim requires a usable `python3` on the caller's `PATH`;
  downstream confirmation added in
  [this comment](https://github.com/leynos/cmd-mox/issues/535#issuecomment-7827617883).
- [#536](https://github.com/leynos/cmd-mox/issues/536) and
  [#537](https://github.com/leynos/cmd-mox/pull/537) (existing): users' guide
  contradictions and their clarifying pull request. Neither affects this
  repository because it does not use record/replay.
- [#539](https://github.com/leynos/cmd-mox/issues/539) (new): runnable guide
  examples do not close standard input; repository-owned guidance tells readers
  to close standard input for shim calls that would otherwise inherit it.

Known limitations of this adoption:

- The pin is an exact pre-release (`0.3.0b1`); refreshing to the final 0.3.0
  release requires re-running the vendoring and verification procedure.
- The shim startup regression is open upstream; the suite remains fast in
  aggregate, but per-shim cost is higher.
- Python 3.12 shim bootstrap remains broken upstream (#425). The `make test`
  recipe sets `PYTHONSAFEPATH=1` so the supported gate passes on Python 3.12;
  direct `.venv/bin/pytest` on Python 3.12 also requires `PYTHONSAFEPATH=1` and
  `.venv/bin` first on `PATH`.
- Linux is the only supported platform for the documented workflows, tests
  and maintenance gates; macOS and Windows are explicitly unsupported. The
  Linux performance measurements used Python 3.15.2 on a shared host, and
  `pytest-xdist` execution was not measured.
- The vendored guides are pinned to `v0.3.0-beta1` and must not be hand-edited.

## Refreshing the guides

To refresh the vendored guides for a new release:

1. Resolve the release tag to its full commit SHA independently.
2. Check out that commit in a clean upstream checkout.
3. Run `vendor_tagged_guides_cli.py` with the same `--map` arguments and the
   new tag; keep the generated provenance notice and without editing it by hand.
4. Confirm the generated files are reproducible in a second output directory,
   check local links and protected example markers, and run the documentation
   gates.
5. Update this record, the pin in `pyproject.toml`, `uv.lock`, and the
   postmortem or a new postmortem as appropriate.
