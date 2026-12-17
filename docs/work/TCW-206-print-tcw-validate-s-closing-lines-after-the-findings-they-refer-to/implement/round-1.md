# Implement round 1

Worked on branch `fix/TCW-206` in the worktree `TCW-wt-bugs`, with TCW-219
and TCW-220, using the worktree's own virtual environment. The lifecycle was
driven with that environment's `tcw`; the commands used (`work path`,
`advance`, `comment`) do not touch the code this item changes.

## What was done, step by step

**Step 1 — tests written first (AC 1, 2, 4, 5).** New file
`tests/test_validate_output_order.py`:

- `test_the_yaml_problem_comes_before_the_note_that_points_above_it` (AC 1)
  and `test_the_unread_files_note_follows_every_finding` (AC 2) run
  `python -m tcw.cli validate` as its own process with standard error sent
  into standard output's pipe. Before the fix both failed on the order
  itself: the first read
  `['taxonomy and capabilities checks skipped: …', '1 error, 0 warnings, 0 unresolved', 'error: docs/taxonomy/invoice/sample.yaml: …']`,
  the second had the "references in these files were not checked" note
  first and the finding last.
- `test_an_override_is_still_said_first` (AC 5) runs in process with both
  streams sent to one buffer. It passed before the fix, as it should (the
  override lines were already first), so I broke what it observes: with the
  override line moved after the findings it went red on
  `lines[0].startswith("connected project 'core-project' is overridden by …")`.

In `tests/work/jira/test_jira_validate_remote.py`,
`test_the_remote_narration_follows_the_finding_it_explains` (AC 4) sends both
streams to one buffer. Before the fix it failed with the narration line
"tcw: the remaining remote checks were skipped, since Jira rejected the
credentials" first and the error finding second.

**Step 2 — the fix (AC 1-5).** In `tcw/cli.py`: `_report` takes
`run_lines`, prints the findings, calls `sys.stdout.flush()`, prints the run
lines on standard error, then the count; `_cmd_validate` passes it the notes
(and with `--remote`, the notes then the narration) and no longer prints the
notes itself; `_validate_remote` returns `(findings, narration, unreachable)`
and prints nothing. The graph-problem return passes no run lines, as before.
As a check on D2, with the reordering kept and the flush removed, AC 1 and
AC 2 still failed in the same way, because the pipe held standard output
back; with the flush they pass. Commit `8dc24a17f`.

**Step 3 — documentation entries.** Evaluated each entry from
`tcw work docs`:

- `docs/guide/<topic>.md`: fires; `docs/guide/linking-and-validation.md`
  ("What it prints") now says the lines about the run come after the
  findings and before the count, and that the order holds in one pipe (AC 6).
- `docs/changelogs/upcoming/<folder>.md` (`## Fixed`) and
  `docs/release-notes/upcoming/<folder>.md` (`## Fixes`): fire; written.
- `README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`,
  `docs/guide/jira.md`, `examples/*/README.md`, `skills/*/SKILL.md`,
  `skills/configure/references/*`, `docs/development/use-cases.md`: do not
  fire. `skills/setup/references/project.md:27` names the clean count line,
  which is unchanged.

## Test results

Run just now, from the worktree with its virtual environment active:

- `pytest` (bare, as CI runs it): 10002 passed, 139 skipped, exit 0, in 23
  minutes 35 seconds. It started at commit `8867e069c`; the one later code
  commit (`95d437970`) only dropped an unused key from one test's fixture,
  and that file was run again after it: 3 passed.
- `pnpm test`: 19 files, 327 tests passed. `pnpm typecheck` exit 0,
  `pnpm lint` exit 0, `pnpm check:build` exit 0 after the rebuild.

## What the plan or spec got wrong

- The plan put AC 2's fixture as "a work item whose `tcw-work-item.yaml`
  cannot be parsed" and expected it to give the note; it does, and it does
  not also give the "checks skipped" note (work item files are not among
  the roots whose YAML error skips the component checks), so AC 2's test
  checks one run line, not two. No change to the design.
- The plan's Step 1 said to reuse the existing override test's setup; its
  fixture lives in another test module, so the new test builds the same two
  projects itself. The finding it orders against is the `unresolved` line
  for the orchestrator's manifest entry that the override replaces.

## Records changed

None, as `capabilities.yaml` declares.

## Rejections answered

None; this is the first round.
