# Agent Instructions

Guidance for agents working in this repository. Read this before changing
tracked files.

## Commit gates

Prefer Makefile targets over running commands directly. Run the gates
sequentially rather than in parallel; this repository relies on build caching,
and sequential runs benefit from it.

Run the full sequence before committing:

```bash
make check-fmt
make lint
make typecheck
make test
```

`make typecheck` runs the Codex skill-creator `quick_validate.py` over changed
skills when the tool is installed, and prints a warning and skips that check
when it is not; a missing skill-creator is not a reason to stop.

## Changes under `skills/`

Every skill is a directory containing a `SKILL.md` whose YAML frontmatter is an
Agent Skills manifest. The manifest `name` is the discovery name; a skill whose
manifest omits it is not discoverable by a strict loader.

`make lint` depends on `skill-manifest-check`, so the manifest contract is
already enforced by the standard gate sequence above. When adding, renaming, or
editing anything under `skills/`, the following are required:

- Run `make lint`. It runs `skill-frontmatter-lint` (`yamllint` over each
  extracted frontmatter block) and `skill-manifest-validate`
  (`skills-ref validate` over each skill directory). Both must pass before
  committing.
- Run `make test`. `tests/test_skill_manifests.py` asserts that every shipped
  manifest satisfies the contract, and that `make lint` still enforces it.
- Keep the directory name equal to the manifest `name`.
- Keep `metadata` a mapping of strings to strings. `skills-ref` coerces every
  value with `str(v)` rather than rejecting other shapes, so a list or mapping
  value passes validation but reaches consumers as a Python repr. Encode
  multi-valued entries as a single string.

Do not weaken these checks to make a manifest pass. Fix the manifest instead of
excluding it from `SKILL_DIRS` or relaxing the `yamllint` configuration.

To check one skill or a fixture while iterating:

```bash
make skill-manifest-check SKILL_DIRS=skills/changelog/
```

## Command mocking with CmdMox

The repository pins `cmd-mox==0.3.0b1` in `pyproject.toml` and `uv.lock`.
Release provenance, migration scope, external-command classification and
verification evidence are recorded in the
[CmdMox adoption record](docs/cmd-mox-adoption.md); the evaluation and upstream
findings are in the
[adoption postmortem](docs/postmortems/cmd-mox-v0-3-0-beta1-adoption.md).

- Import only public names from `cmd_mox` (`CmdMox`, `Invocation`, and so on)
  or the documented `cmd_mox.pytest_plugin` entry point. Do not import private
  modules such as `cmd_mox.controller` or `cmd_mox.ipc.server`.
- For shell-running `subprocess.run` calls under CmdMox, pass
  `stdin=subprocess.DEVNULL` unless the call supplies a non-`None` `input=`
  value or an explicit `stdin=` stream. `input=None` creates no pipe and still
  inherits stdin; keep `input=...` and explicit stdin streams where needed.
- Keep the deliberately real-process tests for shell syntax, filesystem
  cleanup, Makefile targets, `git ls-files`, validator scripts and
  `scripts/uv_gate.py`. Do not replace them with mocks without recording a new
  justification in the adoption record.
- The vendored [CmdMox user's guide](docs/cmd-mox-users-guide.md) and
  [v0.3.0 migration guide](docs/cmd-mox-v0-3-0-migration-guide.md) are
  generated imports. Do not edit them by hand; refresh them with the
  `agent-helper-scripts` vendoring tool against a verified tag commit.
- Run tests through `make test`. Its recipe sets `PYTHONSAFEPATH=1` so a
  Python 3.12 shim does not import `cmd_mox/platform.py` instead of the
  standard library (upstream #425). Direct `.venv/bin/pytest` on Python 3.12
  needs `PYTHONSAFEPATH=1` and `.venv/bin` first on `PATH`. The setting is an
  interpreter option, not a CmdMox patch or wrapper; upstream #425 remains open.

## Documentation

Changes that alter skill discovery, installation, or naming belong in
[the users' guide](docs/users-guide.md). Changes to validation tooling,
Makefile targets, or development dependencies belong in
[the developers' guide](docs/developers-guide.md). Changes to CmdMox test
guidance, vendored guides or the dependency pin also belong in the
[CmdMox adoption record](docs/cmd-mox-adoption.md).
