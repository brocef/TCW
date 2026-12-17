---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed.** A separate read-only `adversarial-code-reviewer` agent,
which did not write the code, reviewed the combined change of TCW-206,
TCW-219 and TCW-220 (`4d0d4ca54..2fd9f4c97`, item folders and the generated
web build left out). Its verdict: DONE, with two notes. The session that
wrote the code checked each criterion again below and each note against the
code. An earlier reviewer agent ran but its report never arrived; it is not
counted.

## Checks run

Run just now, from the worktree with its virtual environment active, at
commit `256c2c605` (the whole change, the review fixes included):

- `pytest` (bare, as CI runs it): 10003 passed, 139 skipped, exit 0, in 20
  minutes 6 seconds.
- `pnpm test`: 19 files, 328 tests passed; `pnpm typecheck` exit 0;
  `pnpm lint` exit 0; `pnpm check:build` exit 0.

`documentation-sync` was invoked over the whole change: the entries come
from configuration (`tcw work docs`); `docs/guide/<topic>.md`,
`docs/changelogs/upcoming/<folder>.md` and
`docs/release-notes/upcoming/<folder>.md` fire and are written; the others
do not fire (no installation, ticket, key, setup, skill, example or layout
change).

## Acceptance criteria

1. **Met.** `test_the_yaml_problem_comes_before_the_note_that_points_above_it`
   runs `tcw validate` as its own process with both streams in one pipe and
   checks the three lines in order and exit 1; red before the fix, and red
   with the reordering kept but the flush removed.
2. **Met.** `test_the_unread_files_note_follows_every_finding`, same setup.
3. **Met.** The in-process tests that look for "checks skipped" on standard
   error (`tests/test_validate.py`, `test_validate_target.py`,
   `test_object_folder_shape.py`, `test_legacy_store_config.py`) pass
   unchanged.
4. **Met.** `test_the_remote_narration_follows_the_finding_it_explains`
   (`tests/work/jira/test_jira_validate_remote.py`).
5. **Met.** `test_an_override_is_still_said_first`; it went red when the
   override line was moved after the findings.
6. **Met.** `docs/guide/linking-and-validation.md` ("What it prints").
7. **Met.** The suite line above.

## Reviewer findings and their disposition

- **N1, accepted and fixed here.** With the reader of standard output gone
  (`tcw validate | head -0`), the new flush in `_report` raised before the
  run lines and the count, so the count, which was printed before this
  change, was lost. Confirmed with a new test,
  `test_a_reader_that_stops_early_still_leaves_the_count`, which was red
  (nothing on standard error). Fixed in `_report` (`tcw/cli.py`): a failed
  flush is kept, the run lines and the count are written, then the error is
  raised for `main`, which handles it as before (exit 1). The test now
  passes, with `tests/test_cli_handler.py` and `tests/test_run_in_folder.py`
  (the closed-pipe tests). Commit `256c2c605`. Spec D2 said only that the
  error is "handled the same way"; with this fix that is now true of the
  output as well as the exit code.
- Questions on the graph-problem return, `--remote` unreachable,
  `tcw migrate`'s reuse of `collect_findings`, and other callers: the
  reviewer found no defect, and its line references check out
  (`tcw/migrate/execute.py:533-540` calls `collect_findings` and never
  `_report`).

## Records

`capabilities.yaml` declares no change; [Validate a project](tcw://tcw.capabilities/cli/validate-a-project)
says findings go to standard output and notes and the count to standard
error, and still describes the command.

## Verdict

Accepted. The qa verdict belongs to the session that started this work.
