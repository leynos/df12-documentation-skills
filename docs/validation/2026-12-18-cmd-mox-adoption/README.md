# CmdMox adoption performance evidence, 18 December 2026

These files are the raw benchmark output collected for the adoption of CmdMox
v0.3.0-beta1 (issue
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
- Subprocess calls used captured output, `stdin=subprocess.DEVNULL` and no
  shell unless the workload explicitly ran documented shell text.

## Contents

| File                       | Workload and fields                                                                                                                                                                                                                                                          |
| -------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `full-suite.jsonl`         | `pytest -v tests`, 323 tests, two alternating rounds. Each record has `wall_s`, `returncode`, `maxrss_kib`, a short output `tail`, `label` and `round`; summaries have `runs_s`, `median_s`, `min_s`, `max_s`, `failures` and `maxrss_kib`.                                  |
| `target-modules.jsonl`     | The two CmdMox modules, 27 tests, four alternating rounds; same fields as `full-suite.jsonl`.                                                                                                                                                                                |
| `microbenchmarks.jsonl`    | Four alternating rounds of within-process CmdMox controller lifecycle samples (`lifecycle_ms`), 20 successful stub shim invocations (`shim_ms`) and 20 error-path mock invocations (`error_shim_ms`). Per-round arrays are sample averages across the invocations or cycles. |
| `shim-startup.json`        | Twelve alternating invocations of a symlinked shim with no `CMOX_IPC_SOCKET`, stopping at `IPC socket not specified`; records `median_ms`, `min_ms`, `max_ms` and all `samples_ms` per version.                                                                              |
| `import-time.json`         | Ten alternating fresh-process runs of plain interpreter startup (`startup_ms`) and `import cmd_mox.shim` (`shim_import_ms`); records medians and all samples per version.                                                                                                    |
| `import-time-profile.json` | Ten alternating `-X importtime` runs of the shim script; records cumulative `cmd_mox` and `cmd_mox.controller` import milliseconds and samples per version.                                                                                                                  |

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

`SHA256SUMS` records the digest of every file, with the README digest first and
the remaining paths in `LC_ALL=C` order.
