# Every uv call goes through the vendored helper, which cleans the environment,
# uses the global uv cache, runs offline first and goes online at most once. See
# https://github.com/leynos/shared-actions/tree/main/uv_gate for the contract.
UV_GATE ?= python3 scripts/uv_gate.py
UV ?= uv
# The helper finds uv on PATH, so a caller's UV=/path/to/uv is honoured by putting
# that uv's directory first on PATH for every recipe.
export PATH := $(if $(findstring /,$(UV)),$(patsubst %/,%,$(dir $(UV))):)$(PATH)
# A UV given on the command line or in the environment must be uv itself or an executable
# file named uv: the helper finds uv on PATH by that name and would otherwise use another.
ifneq ($(filter command line environment,$(origin UV)),)
ifneq ($(UV),uv)
ifeq ($(findstring /,$(UV)),)
$(error UV=$(UV) must be uv or a path to an executable file named uv)
endif
ifeq ($(shell test -f '$(UV)' -a -x '$(UV)' && printf y),)
$(error UV=$(UV) is not an executable file)
endif
ifneq ($(notdir $(UV)),uv)
$(error UV=$(UV) must be named uv)
endif
endif
endif


SHELL := /usr/bin/env
.SHELLFLAGS := bash -c

CODEX_HOME ?= $(HOME)/.codex
SKILL_CREATOR_CANDIDATES := \
    $(CODEX_HOME)/skills/.system/skill-creator \
    $(HOME)/.agents/skills/.system/skill-creator
SKILL_CREATOR ?= $(firstword $(wildcard $(SKILL_CREATOR_CANDIDATES)))
QUICK_VALIDATE := $(SKILL_CREATOR)/scripts/quick_validate.py
DIFF_BASE ?= origin/main
CHANGED_MARKDOWN := $(sort $(shell \
	{ git diff --name-only --diff-filter=ACMRT "$(DIFF_BASE)"...HEAD -- '*.md'; \
	  git diff --name-only --diff-filter=ACMRT -- '*.md'; } | sort -u))
CHANGED_SKILLS := $(sort $(shell \
	{ git diff --name-only --diff-filter=ACMRT "$(DIFF_BASE)"...HEAD -- 'skills/*'; \
	  git diff --name-only --diff-filter=ACMRT -- 'skills/*'; } \
	| awk -F/ 'NF >= 3 { print $$1 "/" $$2 }' | sort -u))

SKILL_DIRS ?= $(sort $(dir $(wildcard skills/*/SKILL.md)))
SKILLS_REF := $(UV_GATE) run --group dev -- skills-ref
YAMLLINT := $(UV_GATE) run --group dev -- yamllint
SKILL_YAMLLINT_CONFIG := {extends: default, rules: {line-length: disable}}

PYTHON_TESTS := tests
# `scripts/uv_gate.py` is the shared-actions helper, vendored byte for byte, so it
# is not edited here; it ships with complete docstrings, so the gate covers it.
INTERROGATE_TARGETS ?= $(PYTHON_TESTS) scripts \
	docs/validation/2026-12-22-prior-art-scenarios/stand-in
# Level 2 prints a MISSED row per undocumented definition, which the
# `interrogate` target fails on: the rounded percentage alone can pass a lone gap.
INTERROGATE_FLAGS ?= -vv --fail-under 100
INTERROGATE ?= $(UV_GATE) run --group dev -- interrogate

# `make fmt` and `make check-fmt` call mdtablefix directly. `--git` selects the
# Markdown files Git tracks and `--include-untracked` adds the untracked files
# Git does not ignore, so a new document is formatted before it is staged.
# Both modes need mdtablefix 0.6.1 or later.
MDLINT ?= markdownlint-cli2
MDTABLEFIX ?= mdtablefix
MDTABLEFIX_SELECT = --git --include-untracked
MDTABLEFIX_RULES = --wrap --renumber --breaks --ellipsis --fences

.PHONY: prepare markdownlint nixie check-fmt lint skill-frontmatter-lint skill-manifest-validate skill-manifest-check skill-creator-validate typecheck test fmt interrogate yamllint actionlint

.DEFAULT_GOAL := markdownlint

prepare: ## Install the locked development environment, offline first
	$(UV_GATE) prepare --group dev

markdownlint:
	@if [ -n "$(CHANGED_MARKDOWN)" ]; then \
		markdownlint-cli2 $(CHANGED_MARKDOWN); \
	else \
		echo "No changed Markdown files to lint."; \
	fi

nixie:
	@if [ -n "$(CHANGED_MARKDOWN)" ]; then \
		nixie $(CHANGED_MARKDOWN); \
	else \
		echo "No changed Markdown files to validate with nixie."; \
	fi

check-fmt: prepare
	git diff --check
	$(UV_GATE) run --group dev -- ruff format --check $(PYTHON_TESTS)
	$(MAKE) markdownlint
	$(MDTABLEFIX) --check $(MDTABLEFIX_SELECT) $(MDTABLEFIX_RULES)

# Interrogate rounds its percentage to one decimal, so `--fail-under 100` alone
# can pass a lone gap in a large repository; fail on any MISSED row as well.
interrogate: prepare ## Enforce complete Python docstring coverage
	@report="$$($(INTERROGATE) $(INTERROGATE_FLAGS) $(INTERROGATE_TARGETS))"; \
	  status=$$?; \
	  printf '%s\n' "$$report"; \
	  test "$$status" -eq 0 || exit "$$status"; \
	  if printf '%s\n' "$$report" | grep -q '| *MISSED *|'; then \
	    printf '%s\n' 'interrogate: undocumented definitions remain; see the MISSED rows above' >&2; \
	    exit 1; \
	  fi

lint: interrogate nixie skill-manifest-check prepare yamllint actionlint
	$(UV_GATE) run --group dev -- ruff check $(PYTHON_TESTS)

skill-frontmatter-lint: prepare
	@set -euo pipefail; for skill_dir in $(SKILL_DIRS); do \
		skill_file="$${skill_dir%/}/SKILL.md"; \
		echo "yamllint $$skill_file frontmatter"; \
		awk 'NR == 1 { if ($$0 != "---") exit 1; print; next } $$0 == "---" { found = 1; print; exit } { print } END { if (!found) exit 1 }' "$$skill_file" | $(YAMLLINT) -d '$(SKILL_YAMLLINT_CONFIG)' -; \
	done

skill-manifest-validate: prepare
	@set -eu; for skill_dir in $(SKILL_DIRS); do \
		echo "skills-ref validate $$skill_dir"; \
		$(SKILLS_REF) validate "$$skill_dir"; \
	done

skill-manifest-check: skill-frontmatter-lint skill-manifest-validate

typecheck: skill-creator-validate prepare
	$(UV_GATE) run --group dev -- ty check $(PYTHON_TESTS)

skill-creator-validate: prepare
	@set -eu; \
	if [ ! -f "$(QUICK_VALIDATE)" ]; then \
		echo "WARNING: skill-creator not found; skipping quick_validate.py."; \
		echo "Searched: $(SKILL_CREATOR_CANDIDATES)"; \
		echo "Set SKILL_CREATOR=<skill-creator directory> to run it."; \
		exit 0; \
	fi; \
	if [ -z "$(CHANGED_SKILLS)" ]; then \
		echo "No changed skills to validate."; \
		exit 0; \
	fi; \
	for skill in $(CHANGED_SKILLS); do \
		echo "quick_validate $$skill"; \
		$(UV_GATE) run --group dev -- python "$(QUICK_VALIDATE)" "$$skill"; \
	done

# CmdMox 0.3.0b1's shim imports uuid before its sys.path bootstrap, so on
# Python 3.12 a symlinked shim can resolve cmd_mox/platform.py as stdlib
# platform (upstream #425). PYTHONSAFEPATH keeps the script directory off
# sys.path without patching or wrapping CmdMox.
test: typecheck prepare
	PYTHONSAFEPATH=1 $(UV_GATE) run --group dev -- pytest -v $(PYTHON_TESTS)

fmt: ## Format Markdown sources
	$(MDTABLEFIX) --in-place $(MDTABLEFIX_SELECT) $(MDTABLEFIX_RULES)
	$(MDLINT) --fix "**/*.md"

# `YAMLLINT` above runs from the uv dev group; the tree-wide gate uses the copy
# the estate installer puts on PATH.
TREE_YAMLLINT ?= yamllint
ACTIONLINT ?= actionlint

# yamllint reads `.yamllint.yml`, which extends `.yamllint-estate.yml`, and
# resolves that path against the working directory, so it runs from the root.
yamllint: ## Lint every tracked YAML file strictly
	git ls-files -z '*.yml' '*.yaml' | xargs -0 -r $(TREE_YAMLLINT) --strict --

actionlint: ## Lint the GitHub Actions workflows, including their shell scripts
	$(ACTIONLINT)
