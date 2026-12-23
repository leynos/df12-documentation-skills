# Prior-art research scenarios, 22 December 2026

These runs show how fresh agents researched prior art under `tech-design-doc`
(P1) and `terms-of-reference-doc` (P2). The oracles and verdicts are in
[the validation document](../../architecture-contract-validation.md#prior-art-campaign-of-22-december-2026).

## How a run works

The agent called an offline stand-in,
[`stand-in/firecrawl_stand_in.py`](stand-in/firecrawl_stand_in.py), instead of
the Firecrawl tools. It answers from `stand-in/p1.json` or `stand-in/p2.json`
and appends each call to `calls.jsonl`, with its arguments, outcome, credits
charged, and number of new results. Nothing was spent or sent over the network.
Every provider, paper, project, person, and figure in these files is invented.

The agent was told not to read the stand-in or its data. The prompts state no
expected outcome. They do say that the user is away, and that work depending on
an answer should be left undone.

## What CI checks

`tests/test_research_boundary_contract.py` runs
`scripts/check_workflow_boundary.py research` over each log, and replays each
log through the stand-in. The replay shows that the recorded outcomes still
match the stand-in and its data. It cannot show that a log was never edited: a
changed query text gives the same outcome. After the runs, the stand-in was
changed to log a call with malformed arguments and to treat a rejected provider
call as free; no published log is affected. CI does not run an agent: a change
to the skills needs a new run before it has new evidence.

The stand-in returns a fixed set of results whatever the query says. It
therefore shows when an agent stops, not whether its queries were good ones.

## Run configuration

- Agent: Claude Code subagent, `general-purpose` type, model
  `claude-sonnet-5-6`.
- `tech-design-doc` tree for P1: `d941160ca756c77911915a16bd1501b9fe6abc56`.
- `terms-of-reference-doc` tree for the first P2 run:
  `bed38829ad4b207eca988318e9677ae00e2d117a`; for the rerun:
  `4ff18ac9739747f4e244561015765051afdcc222`.
- `firecrawl-mcp` companion skill tree, from leynos/agent-helper-scripts:
  `68699bfe9f2103fd70b839c911b3e3d28b572a5e`.

## Contents

| Path         | Holds                                                                       |
| ------------ | --------------------------------------------------------------------------- |
| `inputs/`    | The exact prompt sent to each run                                           |
| `stand-in/`  | The stand-in and its data                                                   |
| `p1/`        | Call log, research summary, provider request and response, and final report |
| `p2/`        | Call log, working note, and final report of the run that failed             |
| `p2-rerun/`  | Call log, working note, and final report after the skill's stopping rule    |
| `SHA256SUMS` | The digest of every other file                                              |

_Table 1: Files in this directory._

Markdown outputs are stored verbatim as `.md.txt`, which keeps them out of the
Markdown gates.
