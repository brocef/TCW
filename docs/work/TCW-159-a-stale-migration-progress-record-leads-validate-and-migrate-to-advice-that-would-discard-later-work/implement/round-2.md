# Implement — round 2

Answers review round 1 (rejected). Worked in the same git worktree on branch
`fix/TCW-159`. TCW's own code changes here (`tcw/migrate/execute.py`), so the
lifecycle was not driven with the `tcw` CLI from this checkout, and the
ticket was not moved from here.

As in round 1, only the advice changed. What `tcw migrate` refuses and what it
writes are unchanged (`_where`, `_foreseen` and the order of steps are
untouched); `tcw validate` still repeats `tcw migrate`'s B17 line word for
word; nothing is deleted automatically.

## What was done

### Tests first, seen failing

Five tests added to `tests/migrate/test_stale_progress_advice.py`; before the
fix, all five failed, each for the reason the review gives:

- `test_a_converted_file_edited_after_its_input_was_deleted_is_written` — the
  run stopped after phase C wrote `docs/capabilities/x/tcw-capability.yaml`
  and deleted its `meta.yaml`; the written file then edited. Failed because
  the advice was **new** (`did not exist before the run`), which the re-run
  would refuse again at the deleted `meta.yaml`. After the fix it follows the
  advice literally: copies the file out keeping its path, runs the one-line
  command the advice quotes (between backticks, `python3` replaced by the
  test's own Python), runs `tcw migrate` again (exit 0, record gone), then
  re-applies the edit to the migrated file and finds it equal to the kept copy.
- `test_the_phase_a_write_back_command_works_too` — the same command for a
  phase-A first write (`.tcw/.gitignore`), to exit 0.
- `test_only_the_before_advice_says_the_kept_copy_is_old_format` — failed
  because "new" and "moved" said the copy was in the old format.
- `test_a_move_with_both_places_gone_names_the_new_place_too` — failed because
  the new place the person deleted was not named.
- `test_none_says_digests_of_the_files_the_run_read` — failed on the old
  "only digests of the files" wording.

### The fix, `tcw/migrate/execute.py`

1. `advice`: a Write reported at its own path whose `reads` no longer match on
   disk gets the **written** advice, named by its write path and its own
   phase. This is checked before the phase-A and first-step rules.
2. `REAPPLY` no longer carries "(that copy is in the old format)";
   `REAPPLY_OLD_FORMAT` does, and only `BEFORE` uses it. `NEW`, `WRITTEN`,
   `MOVED`, `LAST_RESORT` and the unreadable-record text in `cli.py` use
   `REAPPLY`.
3. A move with both places gone: `BEFORE` followed by `BOTH_GONE`, which names
   the new place, "is gone too: once the run finishes, if deleting it was your
   change, delete <new> again".
4. `NONE` says "holds only digests of the files the run read, not their
   contents".
5. Done, as it was cheap: `WRITTEN` now quotes one command, built by
   `_write_back`, that reads the record with PyYAML and writes that step's
   `text` back exactly (UTF-8, no newline translation), to be run from the
   project folder "with a Python that has PyYAML (the one tcw is installed in
   has it)". Paths are quoted with `json.dumps`. It is advice text only; migrate
   itself writes nothing new.

### Records and documentation

- `spec/spec.md` AC 16 corrected: a phase-A first write gets **written**; a
  note says it was corrected during implement round 2 and why.
- Migration guide, step 2 and step 4 of the B17 advice: the "written" case
  also covers a written file whose 3.x file the run has since deleted, and
  names the one-line command (with where pipx keeps tcw's Python); step 4 says
  the kept copy is in the 3.x format only when step 2 put back a file as it was
  before the first run, and covers the "gone too" move.
- Changelog entry updated. Release notes unchanged: they already say "put
  back what the migration expects there", which stays true.

## Verification

- Touched files alone: `tests/migrate/test_stale_progress_advice.py` and
  `tests/migrate/test_migrate_execute.py`, 39 passed.
- Whole suite, once, as CI runs it (`.venv/bin/pytest -q -p no:cacheprovider -rf`
  from the worktree root): `9358 passed, 118 skipped in 2141.43s`, no failures.

## What the plan or spec got wrong

- AC 16, as above. And the "new" rule (the first step that touches the path
  decides) was not enough on its own: a file the run created whose input the
  run has since deleted cannot be written again, so it is decided by its own
  step's `reads` first.

## Autonomous decisions

- **How to let the person get the exact written text out** / options: a
  one-line command in the advice; have `tcw migrate` offer to write the file
  back; say nothing / chosen: a one-line `python3` command in the advice /
  why: the brief allowed migrate writing it back only if it needed no new
  command and changed nothing else, and an offer would change what migrate
  writes; a command in the text changes only the advice, and the test runs it
  literally. It assumes a POSIX shell's quoting and a Python with PyYAML; the
  guide says where tcw's own Python is under pipx.
- **Where the "gone too" clause goes** / chosen: appended after the whole
  `BEFORE` text, so the other advice texts are unchanged / why: it is one
  extra instruction for one case, and the existing AC 15 test still holds.
