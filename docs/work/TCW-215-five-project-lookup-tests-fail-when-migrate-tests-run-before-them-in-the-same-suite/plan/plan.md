# Plan — Five project-lookup tests fail when migrate tests run before them in the same suite

All work in the worktree `/Users/brian/Projects/TCW-wt-tests`, branch
`fix/TCW-215` (shared with TCW-214 and TCW-96), using its own virtual
environment (`.venv/bin/pytest`, `.venv/bin/tcw`).

## Steps

1. **`check_after` restores what it found, with its tests.**
   - Change `tcw/migrate/execute.py`, `check_after`: record
     `opened = layered.command_state() is None` before the
     `end_command()`/`begin_command()` pair; wrap the rest of the body in
     `try`/`finally`, and in the `finally` call `layered.end_command()` when
     `opened`. Say in the docstring that a caller outside a command is left
     outside one.
   - Create `tests/migrate/test_check_after_command.py` with:
     - `test_check_after_leaves_no_command_open`: a TCW 4.0 project
       (`tests.projectfiles.write_config`), `check_after(root, [], work=False)`
       with no command open; afterwards `command_state()` is None and
       `tcw.store.project._OPEN` is None.
     - `test_check_after_keeps_a_command_open`: inside
       `begin_command()`/`end_command()`, with a marker put in
       `command_state()` first; afterwards a command is still open, its
       state is a new dictionary without the marker.
   - Done when: both tests pass; `test_check_after_leaves_no_command_open`
     fails against the old body (run once by hand), while
     `test_check_after_keeps_a_command_open` passes against it, since it
     guards the fix from ending a caller's command rather than showing the
     defect (corrected at review; implement round 1 says so); and spec
     criteria 1 and 2 pass:
     `pytest -q tests/migrate/test_stale_progress_advice.py tests/test_project_lookup.py`
     and `pytest -q tests/migrate/ tests/test_project_lookup.py`.

2. **The guard.**
   - Change `tests/conftest.py`: an autouse fixture
     `_no_command_left_open` that, after the test, checks
     `tcw.config.command_state()` and `tcw.store.project._OPEN`; if either
     is set, calls `tcw.config.end_command()` and fails with
     "this test left a tcw command open (tcw.config.begin_command without
     end_command); the next test would read its cached registry and
     configuration".
   - The sweep run made at spec, with a temporary version of this guard on
     the unchanged code, names every test that leaks. Each one found is
     either the `check_after` path (fixed by step 1) or fixed here; the list
     and how each was settled go in the implement round.
   - Done when: the full suite passes with the guard; with step 1 reverted
     by hand, the guard fails the stale-progress tests with its message
     (spec criterion 4).

3. **Documentation Sync** (one block, evaluated with the
   `documentation-sync` skill):
   - `docs/changelogs/upcoming/TCW-215-five-project-lookup-tests-fail-when-migrate-tests-run-before-them-in-the-same-suite.md`
     (**Any-Code-Change** fires): `## Fixed` for `check_after`, `## Internal`
     for the guard.
   - **Public-API** (README, release notes, examples): does not fire; no
     user-visible behavior changes.
   - **Contributor-Workflow-Change** (`CONTRIBUTING.md`): does not fire; how
     to run the tests is unchanged, and the guard explains itself when it
     fails.
   - All other entries (Documentation-Layout, Jira, Guide-Topic,
     Skill-Driven-Component, Configuration-Key, Project-Setup): do not fire;
     nothing they describe changes.

## Verification

- Spec criterion 5, the full suite as CI runs it (bare `pytest` from the
  worktree root, the worktree's virtual environment first on `PATH`), is run
  once for all three items on this branch at review.
- Nothing here needs checking outside the tests: no command's behavior
  changes.
