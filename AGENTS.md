# AGENTS.md

## Project overview

This Python 3.12+ package emulates a GPS receiver and emits NMEA 0183 sentences.
Runtime modules live in `src/nmea_gps_emulator/`. Tests in `tests/` are grouped by behavior.

- `__main__.py` parses CLI arguments. `main.py` coordinates interactive and headless sessions.
- `nmea_gps.py` updates positions and builds sentences. `custom_thread.py` handles transport and timing.
- Reuse `validators.py` for parsing, `utils.py` for prompts, `types.py` for shared types and `constants.py` for defaults.

## Environment and commands

Use uv through the Makefile or `uv run`. Keep dependencies local to the project.
Configure tools in `pyproject.toml`. Let uv update `uv.lock` and Hatch generate `_version.py`.

- `make sync` sets up runtime and development dependencies.
- `make run ARGS="--help"` checks the CLI entry point.
- `uv run --extra dev pytest -q tests/test_nmea.py` runs a focused suite. Substitute the relevant test path.
- `make test` runs all tests with coverage.
- `make lint`, `make format-check` and `make typecheck` run individual checks.
- `make check` runs all three checks and the test suite.
- `make verify` adds lockfile and Git diff checks, a build and an online dependency audit.
- `make format` rewrites source and tests. Use `uv run --extra dev ruff format <path>` for focused edits.
- `make build` builds distributions. `make audit` checks dependencies for vulnerabilities.
- `uv run --extra dev pre-commit install` installs local hooks.

## Change scope and code quality

- Inspect related code, tests and the working tree first. Preserve unrelated user changes.
- Prefer the smallest maintainable solution. Avoid speculative abstractions and unrelated formatting.
- Preserve public APIs unless the task requires a change. Justify new runtime dependencies.
- Follow Ruff and strict mypy settings. Use precise types and explicit return annotations.
- Use Google-style docstrings consistent with PEP 257 and Ruff settings.
- Document all classes with a concise summary of their responsibility.
  Use one-line docstrings for simple classes and multi-line docstrings
  when additional context is useful.
  Include an example sentence for individual NMEA sentence classes.
- Use one-line docstrings starting with "Tests for ..." for test classes.
- Use multi-line docstrings for functions and methods, including private ones.
  Include `Args:`, `Returns:` and `Raises:` where applicable.
  Omit `Returns:` for functions and methods that only return `None`.
- Never weaken checks or assertions to pass validation. Explain any suppression and specify its error code.
- Use `print()` for interactive menus, prompts and input validation feedback.
- Send CLI argument errors to `stderr`.
- Use `logging` for runtime status, diagnostics and operational errors.
- Never report the same error through both `print()` and `logging`.
- Respect `--quiet` by keeping informational output under logging control.

## Emulator behavior

- Preserve NMEA field order, precision, uppercase two-digit checksums and CRLF terminators.
- Preserve UTC timestamps, hemisphere indicators, speed in knots, heading in degrees and altitude in meters.
- Keep CLI flags, defaults, exit codes and error streams compatible. Headless mode must never prompt.
- Preserve serial, TCP server, TCP stream and UDP stream behavior. Close connections on shutdown.
- Keep blocking transport work off the control loop and ensure worker threads can terminate.

## Testing and debugging

1. Reproduce the issue and identify its cause.
2. Add a failing regression test near the affected behavior when practical.
3. Implement a focused fix and run the relevant tests before full validation.

Use pytest with the existing unittest and Hypothesis patterns. Test observable behavior.

- Check full sentences against known examples and exercise coordinate and input boundaries.
- Cover CLI parsing and dispatch, including invalid arguments and interactive versus headless behavior.
- Mock serial devices and use mocks or loopback sockets for networking. Avoid arbitrary sleeps.

## Security and contributions

- Keep credentials, private keys, local device details and environment files out of commits and logs.
- Use semantic commit and PR titles. Follow branch prefixes in `.github/workflows/pr-validation.yml`.
- Include a PR description and link relevant issues. Keep files within the 10 MB limit.

## Continuous improvement

When a recurring development issue is identified:

1. Identify the root cause.
2. Prefer prevention through tests, linters or type checking.
3. Document project-specific knowledge when useful.
4. Suggest an AGENTS.md update for recurring mistakes.
5. Avoid redundant, speculative or overly specific instructions.
6. Suggest removing obsolete or conflicting instructions.

Do not modify agent instructions or quality gates without explicit approval.

## Definition of done

- Cover changed behavior with tests and update documentation for user-visible changes.
- Run `make check` after code changes. Review the final diff and run `make verify` before submitting a PR.
- Summarize the change, root cause for fixes, verification results and any checks skipped or blocked.
