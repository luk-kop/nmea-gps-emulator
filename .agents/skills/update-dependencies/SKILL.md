---
name: update-dependencies
description: Review or upgrade Python dependencies in this uv repository, including read-only checks and targeted package updates. Skip routine environment sync and unrelated test failures.
---

# Update dependencies

Respond in the user's language. Follow AGENTS.md and honor explicit choices.

## Preview

Read the working pyproject.toml, uv.lock and Makefile. Check Git status and both staged and unstaged dependency changes. Use the current working files as the baseline. Run `uv lock --check` before previewing upgrades. Report existing lockfile discrepancies separately from proposed updates.

- **Default** — run `uv lock --upgrade --dry-run` to include direct and transitive dependencies. Change only uv.lock and validate with `make verify`.
- **Named packages** — use `uv lock --upgrade-package ruff --dry-run` for `$update-dependencies ruff`. Repeat the flag for multiple packages. Include required transitive changes.
- **check** or report-only — stop after reporting the preview. Leave files and the environment untouched.
- **deep** — also review intermediate releases, advisories, migration steps and relevant tests for all proposed updates. Check `build-system.requires` separately against PyPI and identify build tools absent from `uv.lock`.

Combine scope, depth and read-only mode as requested. Report resolution failures. Only change declared requirements on explicit request. Preview such edits in a temporary project copy with the working lock and README.md. For previews outside Git, set `SETUPTOOLS_SCM_PRETEND_VERSION=0.0.0` only for the temporary uv command so Hatch can resolve metadata.

## Review and confirm once

Summarize direct version changes, group routine transitive updates, and highlight additions, removals, marker changes and risks. Check Python compatibility and platform wheels where relevant. Focus official release-note research on major upgrades, likely breaking changes (including pre-1.0 tools) and significant security fixes. Link findings to affected project usage. State uncertainties. When release notes are unavailable, mark the risk for those releases as unknown. Keep private package names and credentials out of public queries.

Stop if nothing changes. Otherwise ask once to apply, revise or cancel the plan, unless already approved. Use native questions when available. Skip separate questions about defaults. Wait for approval before writing.

## Apply and verify

1. Recheck for concurrent edits and save working originals outside the repository. Apply approved changes using the preview command without `--dry-run`. Compare the diff with the baseline and pause before syncing if scope changed.
2. Run `UV_LOCKED=1 make sync`, then `make verify` once. It includes `make check`, build and audit. Preserve quality gates and audit policy.
3. On failure, distinguish regressions, pre-existing issues and infrastructure errors. Offer targeted repair, rollback or keeping changes. Wait for the user's choice. Restore only session edits, preserve concurrent work and the index, and resync after rollback if needed.
4. Report actual changes, verification results and remaining risks. Suggest a semantic commit title on success. Commit, push or open a PR only on explicit request.
