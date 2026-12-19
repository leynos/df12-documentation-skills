# Netsuke v0.1.0

**YAML and Jinja in. Ninja out.**

Netsuke v0.1.0 is the first full release of a build-system compiler that
separates describing a build from executing it. Write rules, targets, and
dependencies in a readable YAML manifest, use Jinja to generate the repetitive
parts, and let [Ninja](https://ninja-build.org/) handle incremental and
parallel execution.

Netsuke has no language-specific build model. It can orchestrate C compilation,
Cargo builds, image processing, website generation, or a repository's quality
gates.

## What v0.1.0 delivers

- **A declarative build model.** Write reusable rules, file targets, named
  actions, default targets, and explicit, implicit, and order-only
  dependencies. Use Jinja variables, macros, `foreach`, `when`, and globbing to
  construct the graph before execution. Dependency-only aggregates need no
  dummy shell command. Executable actions and phony targets run whenever
  reached, even when a file of the same name exists.
- **Inspect the build before running it.** Netsuke validates the manifest and
  checks for duplicate outputs, missing rules, and dependency cycles.
  `netsuke generate` emits Ninja files; `netsuke graph` produces Graphviz DOT
  or standalone HTML. Generation is byte-for-byte deterministic for the same
  manifest, environment, platform, recipe-shell selection, and Netsuke version.
- **Discover what a project can do.** `netsuke help targets` lists available
  targets and actions, including conditional entries, without rendering recipes.
  `netsuke --json help targets --edges` exports the dependency graph and
  unrendered recipes in a versioned machine-readable format.
- **Control how work runs.** `console: true` streams output from long-running
  recipes through Ninja's console pool. `dependency_order: serial` runs a
  direct dependency list in declaration order, and
  `command_isolation: isolated` starts each command-list entry from the
  action's initial working directory and environment. Independent work can
  still run in parallel.
- **Useful diagnostics.** Source-aware validation errors, localized
  messages, readable recipe progress, stage timings, and configurable colour,
  emoji, and progress output. Missing Ninja and failed recipes now produce
  distinct diagnostics; JSON mode provides one versioned result or diagnostic
  document per command.

## A first build

Create a file named `Netsukefile` alongside an existing `input.txt`:

```yaml
netsuke_version: "1.0.0"
targets:
  - name: output.txt
    sources: input.txt
    command: 'cat {{ ins }} > {{ outs }}'
defaults: [output.txt]
```

On a POSIX shell, run:

```bash
netsuke
```

Netsuke generates a Ninja build graph in which `output.txt` depends on
`input.txt`. Ninja runs the command when the output needs rebuilding. The
`{{ ins }}` and `{{ outs }}` markers supply the shell-quoted input and output
paths.

## Install

Install a prebuilt binary with
[cargo-binstall](https://github.com/cargo-bins/cargo-binstall):

```bash
cargo binstall netsuke-build
```

Native installers and prebuilt archives are available with this release:

| Platform | Architectures        | Package                       |
| -------- | -------------------- | ----------------------------- |
| Linux    | x86-64, Arm64        | Debian (`.deb`), RPM (`.rpm`) |
| macOS    | Intel, Apple silicon | Installer package (`.pkg`)    |
| Windows  | x64, Arm64           | Windows Installer (`.msi`)    |

_Table 1: Netsuke v0.1.0 installation packages by platform._

Prebuilt binaries need no Rust toolchain. Linux and macOS packages ship a
manual page and Bash, Zsh, and Fish completions; the Windows MSI includes
PowerShell help and completion. The prebuilt archives have SHA-256 checksum
sidecars; the native installers do not.

Netsuke needs Ninja on `PATH`. The Linux packages install it as a dependency;
other installation routes require a separate Ninja installation. On Windows,
add the Netsuke installation directory to `PATH` after installing the MSI.

Building from crates.io requires the pinned nightly Rust toolchain for Polonius:

```bash
rustup toolchain install nightly-2026-11-10
cargo +nightly-2026-11-10 install netsuke-build
```

See the [installation guide][install] for platform-specific setup and
completion instructions.

## Real projects, not just example manifests

Release admission requires successful downstream migration canaries against
three maintained projects, pinned to known revisions:

- [Repovec Appliance][repovec] – serial orchestration of workspace
  formatting, linting, tests, and package creation.
- [MXD][mxd] – separate PostgreSQL, SQLite, and wireframe-only build lanes,
  selected through an environment variable.
- [OrthoConfig][ortho] – Rust, Python, documentation, and generated
  configuration checks, including native Windows and PowerShell validation.

These manifests form part of the [release-admission suite][canaries] and
provide starting points for migrating existing build orchestration.

The release process uses crates.io Trusted Publishing, checks packaged crate
bytes against the release candidate, verifies staged and downloaded release
asset digests, and requires successful admission evidence for the release
commit before publication.

## Safety and correctness

A `Netsukefile` runs commands. Treat it with the same care as a `Makefile`;
Netsuke is not a sandbox.

v0.1.0 strengthens recipe path interpolation, rejecting ambiguous or unsafe
marker positions rather than guessing how to quote them. It also bounds
manifest expansion, collection operations, file reads, and diagnostic output.
File-reading template filters stay within the workspace; operators control
optional network access and can restrict template access to environment
variables. Project configuration cannot grant itself additional network access.
Arbitrary Jinja values and handwritten shell fragments do not receive automatic
quoting.

Property tests exercise deterministic emission and manifest expansion
invariants. Behavioural, integration, and package-installation tests cover the
build and distribution paths, with initial Kani verification coverage.

Review the [safety boundary][safety] before running manifests from untrusted
sources.

## Upgrading from a beta

- Declare `netsuke_version: "1.0.0"` in every manifest. This is the manifest
  schema version, not the application version.
- Replace old Netsuke `$in` and `$out` substitutions with `{{ ins }}` and
  `{{ outs }}` in both `command:` and `script:` recipes. Dollar-prefixed names
  are now ordinary shell variables.
- Review stricter shell marker, glob filename, file-reading, and
  configuration rules. Remove dependency cycles, including those through
  order-only dependencies, and regenerate previously generated Ninja plans.
- Windows recipes use Windows PowerShell by default. Set
  `NETSUKE_WINDOWS_SHELL=bash` for the explicit Bash compatibility route. The
  MSI now installs under `C:\Program Files\netsuke`; remove obsolete `PATH`
  entries pointing at the former installation directory.

The [migration guide][migration] provides the changes by source beta, required
configuration changes, and remedies for common errors.

## Current boundaries

v0.1.0 is intended for everyday local builds, not as a promise of stable
interfaces. Pin the Netsuke version in automation.

- Recipes are still shell strings. Structured executable arguments,
  recipe environment mappings, and compiler-generated dependency imports (such
  as GCC depfiles) are not implemented.
- The semantic manifest linter, `netsuke check`, is available only in a
  source build with the opt-in `lint` feature. It is not part of the v0.1.0
  release binaries.
- Command-line, configuration, diagnostic schema, and Rust API contracts
  remain pre-stable. Accessibility still requires assistive-technology
  verification.

The next milestone concentrates on stabilizing the command-line contract and
making recipes safer and more explicit. See the [roadmap][roadmap].

## Documentation

- [Quick start][quickstart]
- [User's guide][guide]
- [Template standard library][stdlib]
- [Migration guide][migration]
- [Website](https://df12.studio/netsuke)

Netsuke is available under the ISC licence.

[Full change history since v0.1.0-beta4][compare].

[install]: https://github.com/leynos/netsuke/blob/v0.1.0/docs/users-guide.md#install-netsuke
[quickstart]: https://github.com/leynos/netsuke/blob/v0.1.0/docs/quickstart.md
[guide]: https://github.com/leynos/netsuke/blob/v0.1.0/docs/users-guide.md
[stdlib]: https://github.com/leynos/netsuke/blob/v0.1.0/docs/stdlib-yaml-and-jinja-guide.md
[migration]: https://github.com/leynos/netsuke/blob/v0.1.0/docs/v0-1-0-migration-guide.md
[safety]: https://github.com/leynos/netsuke/blob/v0.1.0/docs/users-guide.md#review-the-safety-boundary
[roadmap]: https://github.com/leynos/netsuke/blob/v0.1.0/docs/roadmap.md
[canaries]: https://github.com/leynos/netsuke/blob/v0.1.0/docs/release-admission-canaries.md
[repovec]: https://github.com/leynos/repovec-appliance/blob/e8f9d709a53f504344230ef52298aeb20b5b7721/Netsukefile
[mxd]: https://github.com/leynos/mxd/blob/737048017901868a885ae23dcd4c0473242eb765/Netsukefile
[ortho]: https://github.com/leynos/ortho-config/blob/2e5c291a53720057d539fb4773efdbf25232f59f/Netsukefile
[compare]: https://github.com/leynos/netsuke/compare/v0.1.0-beta4...v0.1.0
