# Spec — Say in CONTRIBUTING.md how to run the test suite on Windows

## Capability changes

None. This is contributor documentation; no user can do anything new.

## Problem

`CONTRIBUTING.md`'s "Setting up" (`CONTRIBUTING.md:6-25`) and "Running the
tests" (`:27-64`) say nothing about Windows, though the suite has passed
there since TCW-231 (9950 passed on Windows 11, 2026-12-16). A contributor
on Windows meets these, checked on this machine at spec time:

1. **The setup command fails in Command Prompt.** `pip install -e '.[dev]'`
   (`CONTRIBUTING.md:11`) gives `ERROR: '.[dev]' is not a valid editable
   requirement`, because cmd does not remove single quotes. With
   `".[dev]"` it works. PowerShell and Git Bash accept the single quotes.
2. **Git for Windows is required.**
   - The tests find `bash` through `git --exec-path` (`tests/_gitbash.py:9-17`),
     so `git` must be on `PATH`. They run the plugin's scripts with that
     `bash`, because a bare `bash` on Windows can be WSL's.
   - TCW runs hooks with Git's `sh` (TCW-233, `tcw/work/hooks.py:61-89`).
3. **pip must be in the environment.** `tests/test_shipped_prompts.py:120`
   builds a wheel with `sys.executable -m pip`. A virtual environment made by
   `uv venv` has no pip (this machine's `.venv`: `pyvenv.cfg` names `uv`,
   and `Scripts\` holds no `pip.exe`), so that test fails there.
   `python -m venv` includes pip.
4. **The environment's programs are in `Scripts\`, not `bin/`.** The
   worktree note in `AGENTS.md` (`AGENTS.md:119-127`), which
   `CONTRIBUTING.md:22-24` links to, gives only `.venv/bin/pip`,
   `.venv/bin/pytest` and `.venv/bin/tcw`.
5. **A full run is slow without parallel workers.** With `pytest -n 10` it
   took 7 to 9 minutes on this machine. `pytest-xdist` is already a dev
   dependency.
6. **Some tests are skipped on Windows**, about 196, each with a reason
   (TCW-231). For example, tests that need a POSIX permission bit, `SIGINT`
   sent to one child, or `pgrep`. A contributor should not read the skips as
   failures.

## Goals

1. `CONTRIBUTING.md` gains a short "On Windows" passage, under "Running the
   tests", covering points 1 to 6, in plain language.
2. `AGENTS.md`'s worktree note gives the Windows paths beside the POSIX
   ones.
3. Nothing else changes.

## Non-goals

- The `pnpm` commands on Windows. They were not tried during the sweep, so
  nothing tested can be said about them.
- Running the suite on Windows in CI (TCW-207).
- Any change to the tests or to code.

## Design

1. In `CONTRIBUTING.md`, after the `pnpm` paragraph of "Running the tests",
   add `### On Windows` with five bullets:
   - Git for Windows on `PATH`, and why;
   - in Command Prompt, the extras in double quotes, `pip install -e ".[dev]"`;
   - an environment with pip in it (`python -m venv`, not `uv venv`), and why;
   - `pytest -n auto` (or a number) for a run of minutes, not much longer;
   - skipped tests each name what Windows lacks, and are not failures.
2. In `AGENTS.md` "Working in a git worktree", after the two POSIX commands,
   add one sentence: on Windows the same programs are under
   `.venv\Scripts\` (`.venv\Scripts\pip`, `.venv\Scripts\pytest`,
   `.venv\Scripts\tcw`).

## Abstraction litmus test

No new operation: documentation only.

## Use cases

- **S-12 Operating system:** its gap on the suite gains a pointer to the
  contributor note.
- **UC-1 to UC-8:** none. This is about working on TCW itself, not about
  using it.

The checklist does not apply beyond question 8 (it costs a UC-1 project
nothing). Every other question is about what TCW does, and this changes
nothing TCW does.

## Acceptance criteria

1. `CONTRIBUTING.md` has an "On Windows" heading under "Running the tests",
   and each of Problem points 1 to 6 is stated there.
2. `AGENTS.md`'s worktree section names `.venv\Scripts\` for Windows.
3. The documentation checks pass: `tests/test_documentation_layout.py`, the
   link and heading checks, and `prettier --check`.
4. Run as written on this Windows machine, the setup command from the note
   installs, and the test command from the note passes with 0 failures.

## Risks

- **The note goes stale.** It names facts the code holds (`_gitbash.py`, the
  pip test), and each bullet says why, so whoever changes those sees what
  to update.
