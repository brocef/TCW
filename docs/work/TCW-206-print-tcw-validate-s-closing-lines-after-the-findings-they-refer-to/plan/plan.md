# Plan — Print tcw validate's closing lines after the findings they refer to

Spec: [`../spec/spec.md`](../spec/spec.md). Worked on branch `fix/TCW-206`
together with TCW-219 and TCW-220; the lifecycle is driven with the branch's
own `.venv/bin/tcw`.

## Steps

**Step 1. Tests that show the defect (red).** In `tests/test_validate.py`,
add tests that run `tcw validate` as its own process
(`[sys.executable, "-m", "tcw.cli", "validate"]`, `stdout=PIPE`,
`stderr=STDOUT`), as TCW-202's `tests/work/test_move.py` test does:

- AC 1: a project whose taxonomy entry holds a loose `sample.yaml` with
  `a: [unclosed`: the lines are the YAML error, then the "checks skipped"
  note, then `1 error, 0 warnings, 0 unresolved` last; exit 1.
- AC 2: a project with a work item whose `tcw-work-item.yaml` cannot be
  parsed, so the "references in these files were not checked" note is
  produced: every `<severity>: ` line comes before that note, and the count
  is last.
- AC 5: with a `TCW_PROJECT_<ID>` override in the environment (reusing how
  the existing override tests set one up), the override line is the first
  line of the combined output, before any finding.

In `tests/work/jira/test_jira_validate_remote.py`, add AC 4: with rejected
credentials, standard output and standard error sent to one `StringIO`
(monkeypatched over `sys.stdout` and `sys.stderr` inside the test), the
error finding comes first, then "the remaining remote checks were skipped",
then the count last; exit code 1.

Done when the new tests fail for the reason the spec gives (wrong order) and
the rest of those files pass.

**Step 2. The fix (green).** In `tcw/cli.py`:

- `_report(findings, project_root, run_lines=())` prints the findings, calls
  `sys.stdout.flush()`, prints each run line on standard error, then the
  count; the docstring says so and cites TCW-206.
- `_cmd_validate` no longer prints the notes itself: it passes `notes` (and,
  with `--remote`, `notes + narration`) to `_report`. The graph-problem return
  (`tcw/cli.py:331-333`) passes none, as today. The docstring and the comment
  before the overrides say the order: overrides, findings, run lines, count.
- `_validate_remote` returns `(findings, narration, unreachable)` and prints
  nothing; it has one caller.

Done when the Step 1 tests pass, and `tests/test_validate.py`,
`tests/test_validate_target.py`, `tests/test_object_folder_shape.py`,
`tests/test_legacy_store_config.py` and `tests/work/jira/` pass.

**Step 3. Full suite.** Bare `pytest`, from the worktree with its `.venv`
active. Done when it passes.

## Documentation Sync

Evaluated with the documentation entries:

- `docs/guide/<topic>.md` [Guide-Topic-Change] fires:
  `docs/guide/linking-and-validation.md:170-175` gains that the lines about
  the run follow the findings and the count closes the run (AC 6).
- `docs/changelogs/upcoming/TCW-206-print-tcw-validate-s-closing-lines-after-the-findings-they-refer-to.md`
  [Any-Code-Change] fires: a `## Fixed` entry.
- `docs/release-notes/upcoming/<same folder name>.md` [Public-API] fires: a
  `## Fixes` entry in plain language.
- `README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`,
  `docs/guide/jira.md` (no ticket behavior changes; the remote narration's
  order is not described there), `examples/*/README.md`, `skills/*/SKILL.md`,
  `skills/configure/references/*`, `docs/development/use-cases.md`: do not
  fire; nothing they describe changes.

## Verification

- By hand, in the worktree: rerun the reproduction script from the spec and
  read the three lines in order; then `tcw validate 2>&1 | cat` in a copy of
  that project.
