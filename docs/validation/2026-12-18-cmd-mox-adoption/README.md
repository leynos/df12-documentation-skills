# CmdMox adoption evidence, 18 December 2026

These files are the raw benchmark and failure-detection evidence collected for
the adoption of CmdMox v0.3.0-beta1 (issue
[#26](https://github.com/leynos/df12-documentation-skills/issues/26)). The
analysis, methodology and limitations are recorded in the
[adoption postmortem](../../postmortems/cmd-mox-v0-3-0-beta1-adoption.md#performance).
The repository-owned provenance and migration records are in the
[CmdMox adoption record](../../cmd-mox-adoption.md).

## Status of this evidence

These are local measurement records, not continuous integration results. No
gate regenerates them. They were captured on a shared host with variable
background load, alternating baseline and candidate runs. The exact sample
order is encoded by the `round` and `label` fields. Samples are stored as
produced, without discarding outliers.

## Environment

- Baseline worktree: `/home/leynos/git/issue26-baseline-worktree` at
  `2aa55237cdb7c81b1056a15dffff36260d9a28bd`, `.venv` with `cmd-mox 0.2.0`.
- Candidate worktree: issue #26 branch, `.venv` with `cmd-mox 0.3.0b1`.
- Python: uv-managed `3.15.2` free-threaded build for both worktrees.
- Host: Rocky Linux 10.2, kernel `6.12.0-211.62.1.el10_2.x86_64`, 24 logical
  CPUs; shared host with other work running concurrently.
- Linux is the repository's supported platform; macOS and Windows are
  unsupported.
- Subprocess calls used captured output, `stdin=subprocess.DEVNULL` and no
  shell unless the workload explicitly ran documented shell text.

## Contents

*Table 1: Validation evidence files and their recorded workloads.*

| File                       | Workload and fields                                                                                                                                                                                                                                                          |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `full-suite.jsonl`         | `pytest -v tests`, 323 tests, two alternating rounds. Each record has `wall_s`, `returncode`, `maxrss_kib`, a short output `tail`, `label` and `round`; summaries have `runs_s`, `median_s`, `min_s`, `max_s`, `failures` and `maxrss_kib`.                                  |
| `target-modules.jsonl`     | The two CmdMox modules, 27 tests, four alternating rounds; same fields as `full-suite.jsonl`.                                                                                                                                                                                |
| `microbenchmarks.jsonl`    | Four alternating rounds of within-process CmdMox controller lifecycle samples (`lifecycle_ms`), 20 successful stub shim invocations (`shim_ms`) and 20 error-path mock invocations (`error_shim_ms`). Per-round arrays are sample averages across the invocations or cycles. |
| `shim-startup.json`        | Twelve alternating invocations of a symlinked shim with no `CMOX_IPC_SOCKET`, stopping at `IPC socket not specified`; records `median_ms`, `min_ms`, `max_ms` and all `samples_ms` per version.                                                                              |
| `import-time.json`         | Ten alternating fresh-process runs of plain interpreter startup (`startup_ms`) and `import cmd_mox.shim` (`shim_import_ms`); records medians and all samples per version.                                                                                                    |
| `import-time-profile.json` | Ten alternating `-X importtime` runs of the shim script; records cumulative `cmd_mox` and `cmd_mox.controller` import milliseconds and samples per version.                                                                                                                  |
| `mutation-checks/`         | Reproduced mutation-check runs for baseline 0.2.0 and candidate 0.3.0b1: per-run `.cmd` command/exit-status records, raw pytest `.txt` output, `environment.txt` and `restoration.txt`. See [Failure-detection (mutation) checks](#failure-detection-mutation-checks).       |

## Conventions

The raw files use JSON and JSON Lines. Field names are self-describing and
versions are labelled `0.2` and `0.3` for baseline and candidate. Timings in
JSON Lines are in seconds for pytest runs and milliseconds for microbenchmark
samples where the field name says `_ms`.

The `maxrss_kib` values in `full-suite.jsonl` and `target-modules.jsonl` came
from `resource.getrusage(RUSAGE_CHILDREN).ru_maxrss`. That is a cumulative
high-water mark across all child processes in the benchmark process, not
per-run peak memory; it never decreases within a process and depends on sample
order. Do not compare those values as per-version memory.

The `mutation-checks/` text files are captured pytest output stored verbatim
apart from stripping trailing whitespace; `.txt` keeps them outside the
Markdown gates. `SHA256SUMS` records the digest of every file, with the README
digest first and the remaining paths in `LC_ALL=C` order.

## Reproduction

The benchmark driver scripts were local scratch tooling and are not committed.
Each workload can be reproduced from the descriptions in the
[postmortem methodology](../../postmortems/cmd-mox-v0-3-0-beta1-adoption.md#methodology-and-environment)
and the steps below. Use two separate checkouts with the same Python build
(`3.15.2` free-threaded) and dependency set, differing only in the installed
CmdMox version: baseline at `2aa55237cdb7c81b1056a15dffff36260d9a28bd` with
`cmd-mox 0.2.0`, and the #26 candidate with `cmd-mox 0.3.0b1`. Create one
`.venv` per checkout and install the development group in each. Subprocess
calls use captured output, `stdin=subprocess.DEVNULL`, and no shell unless the
workload explicitly runs documented shell text.

Alternate the two checkouts in every round, reversing the order between rounds:
odd-numbered rounds run baseline then candidate, even-numbered rounds run
candidate then baseline. This is the `round`/`label` ordering recorded in the
raw files.

- **Microbenchmarks.** Write one short script that imports `CmdMox` from the
  selected checkout's `.venv` and records four rounds per version, alternating
  as above:
  - Lifecycle: for each of five samples, run 25 cycles of
    `with CmdMox() as mox: mox.stub("cmd-mox-bench").returns(stdout="");
    mox.replay()` and store the mean seconds per cycle.
  - Successful shim: in each of three samples, open `CmdMox()`, stub
    `"cmd-mox-bench"` with `stdout="ok\n"`, call `replay()`, resolve the stub
    with `shutil.which`, run 20 `subprocess.run([shim], ...)` calls, record the
    mean seconds per call, and call `verify()`.
  - Error path: open `CmdMox()`,
    `mock("cmd-mox-fail").times(20).returns(exit_code=64)`,
    call `replay()`, run 20 invocations of the resolved shim asserting exit
    code 64, record the mean, and call `verify()`. One sample per round.
- **Shim startup to IPC error.** For each checkout, create a temporary
  directory and symlink `.venv/lib/python3.15t/site-packages/cmd_mox/shim.py`
  into it as `mktemp`. Run the link with `CMOX_IPC_SOCKET`, `CMOX_IPC_TIMEOUT`,
  `CMOX_SHIM_COMMAND` and `VIRTUAL_ENV` removed and `PATH` beginning with
  `<checkout>/.venv/bin`, capturing output and `stdin=subprocess.DEVNULL`.
  Assert exit code 1 and `IPC socket not specified` on stderr; record wall time
  for 12 alternating samples per version.
- **Fresh-process startup and import.** With the same environment and
  interpreter path, time `python -c 'pass'` and
  `python -c 'import cmd_mox.shim'` for 10 alternating samples per version. For
  the import profile, time `python -X importtime <shim symlink>` and parse the
  cumulative `cmd_mox`, `cmd_mox.shim` and `cmd_mox.controller` lines; run 10
  alternating samples per version and retain one full profile.
- **Pytest workloads.** Run `<checkout>/.venv/bin/pytest -v tests` with `PATH`
  beginning with `<checkout>/.venv/bin` and any `CMOX_*` variables removed;
  record wall time, return code and the tail of output. For target modules, use
  `tests/test_documented_workflows.py tests/test_temporary_file_cleanup.py`.
  Run four alternating rounds for the target modules and two for the full
  suite. Note that `maxrss_kib` from `RUSAGE_CHILDREN` is cumulative and is not
  comparable between rows.

## Python 3.12 gate evidence

The repository declares `requires-python = ">=3.12"`. The supported `make test`
gate was also run in a detached worktree of the candidate with a Python 3.12.13
`.venv` (`UV_PYTHON` pointing at
`/home/leynos/.local/share/uv/python/cpython-3.12-linux-x86_64-gnu/bin/python3.12`):

- Baseline 0.2.0 at `2aa55237cdb7c81b1056a15dffff36260d9a28bd`: `make test`
  passed 323 of 323 in 35.72 s.
- Candidate 0.3.0b1 before the Makefile `PYTHONSAFEPATH=1` mitigation:
  `make test` failed 9 of 323 (314 passed in 29.03 s). The failures were the
  eight `test_documented_workflow_cleans_temporary_files` parametrizations and
  `test_cleanup_scope_for_empty_directory_value[commit]`, all with
  `UnfulfilledExpectationError`.
- Candidate 0.3.0b1 after adding `PYTHONSAFEPATH=1` to the `test` recipe:
  `make test` passed 323 of 323 in 37.04 s.

The failure is upstream issue
[#425](https://github.com/leynos/cmd-mox/issues/425); the setting is a standard
CPython interpreter option, not a CmdMox patch or wrapper.

## Failure-detection (mutation) checks

`mutation-checks/` records a fresh reproduction of the five representative
mutation checks on 18 December 2026. Each case mutates the documented shell
block in the named skill file, runs the specified pytest node with
`pytest -q --color=no -p no:cacheprovider` under `env -i` with `HOME`, a minimal
`PATH`, `LANG=C.UTF-8` and `LC_ALL=C.UTF-8`, captures the raw output, and then
restores the file with `git checkout --`. The exact command and exit status are
in each case's `.cmd` file; the raw output is in the matching `.txt` file.

- Baseline: `/home/leynos/git/issue26-baseline-worktree`, detached at
  `2aa55237cdb7c81b1056a15dffff36260d9a28bd`, Python `3.15.2`, `cmd-mox 0.2.0`.
- Candidate: the issue #26 worktree at `e3111a2`, Python `3.15.2`,
  `cmd-mox 0.3.0b1`.
- Both worktrees show no tracked changes after the mutations are reverted:
  `git status --short --untracked-files=no` is empty and `git diff --exit-code`
  for the two skill files exits 0; see each `restoration.txt`.
- Per-run records are `mutation-checks/{baseline,candidate}/<case>.cmd` (for
  example `mutation-checks/baseline/wrong-arg.cmd`) and the matching `.txt`
  output (for example `mutation-checks/baseline/wrong-arg.txt`).

*Table 2: Reproduced mutation-check outcomes.*

| Case                       | Mutation and test target                                                                                                                                                                           | Baseline 0.2.0                                                                                                                                                                      | Candidate 0.3.0b1                                                                                                              |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| `missing-commit-preflight` | Remove `git status --short` from `skills/commit-message/SKILL.md`; run `tests/test_documented_workflows.py`                                                                                        | Exit 1; 4 failed, 4 passed in 13.02 s; `UnfulfilledExpectationError` (`expected calls=4`, observed 3); 4 malformed-JSON tracebacks in 26,785 bytes (26,529 without trailing spaces) | Exit 1; 4 failed, 4 passed in 4.99 s; same error; 0 malformed-JSON tracebacks in 23,388 bytes (23,100 without trailing spaces) |
| `extra-git-call`           | Duplicate `git status --short`; run `tests/test_documented_workflows.py::test_documented_workflow_cleans_temporary_files[success-commit]`                                                          | Exit 1; 1 failed in 1.53 s; `UnexpectedCommandError` (`expected calls=4`, observed 5); 1 malformed-JSON traceback                                                                   | Exit 1; 1 failed in 1.61 s; same error; 0 malformed-JSON tracebacks                                                            |
| `wrong-arg`                | Change `mktemp -d` to `mktemp -d -t extra`; run the same `[success-commit]` node                                                                                                                   | Exit 1; 1 failed in 1.25 s; `UnexpectedCommandError` (`Expected: mktemp('-d')`, `Actual: mktemp('-d', '-t', 'extra')`); 1 malformed-JSON traceback                                  | Exit 1; 1 failed in 1.21 s; same error; 0 malformed-JSON tracebacks                                                            |
| `zero-unlink`              | Add `unlink "$PR_BODY_DIR/absent"` in the empty PR directory branch of `skills/pr-creation/SKILL.md`; run `tests/test_temporary_file_cleanup.py::test_cleanup_scope_for_empty_directory_value[pr]` | Exit 1; 1 failed in 0.89 s; `UnexpectedCommandError` (`expected calls=0`, observed 1, last call `unlink('/absent')`); 1 malformed-JSON traceback                                    | Exit 1; 1 failed in 0.69 s; same error; 0 malformed-JSON tracebacks                                                            |
| `zero-rmdir`               | Add `rmdir "$PR_BODY_DIR"` in the same branch; run the same `[pr]` node                                                                                                                            | Exit 1; 1 failed in 0.83 s; `UnexpectedCommandError` (`expected calls=0`, observed 1, last call `rmdir('')`); 1 malformed-JSON traceback                                            | Exit 1; 1 failed in 0.77 s; same error; 0 malformed-JSON tracebacks                                                            |

The candidate runs emitted no `IPC received malformed JSON` tracebacks. The raw
captures before trailing-space stripping contained 26,785 bytes for the
baseline missing-preflight module run and 23,388 bytes for the candidate run;
the corresponding committed `.txt` files are 26,529 and 23,100 bytes because
only trailing whitespace was stripped. The earlier benchmark run's 89
malformed-JSON tracebacks in 95,675 bytes remain a separate measurement.
