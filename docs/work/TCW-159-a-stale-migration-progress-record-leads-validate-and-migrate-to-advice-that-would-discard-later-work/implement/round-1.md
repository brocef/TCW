# Implement — round 1

Worked in a git worktree on branch `fix/TCW-159`, made from `main` at
`86db3a53`. This item changes TCW's own code (`tcw/migrate/`,
`tcw/validate.py`), so the lifecycle was not driven with the `tcw` CLI from
the changed checkout; the ticket was not moved from here (the run's lead
moves it). Answers no rejection: this is the first round.

Only the advice changed. What `tcw migrate` refuses and what it writes are
unchanged: `_where`, `_foreseen` and the order of steps are untouched, and
every existing test in `tests/migrate/` passes with only the one assertion of
the old advice text changed.

## What was done

### Step 1 — tests, failing

`tests/migrate/test_stale_progress_advice.py`: one test per spec criterion
(AC 1-7, 9, 10, 12-16), plus one for a deletion's waited-for file that no step
writes (last resort), and a second AC 16 test for a file first written in
phase A (see "What the plan or spec got wrong"). Each run is interrupted with
`stop_at` from `test_migrate_execute.py` and then a file is edited by
appending a line, deleted, or removed. `tcw validate` runs through
`tcw.cli.main(["validate"])` with the current folder at the project.

Seen red before any code: 14 failed, 2 passed (AC 7 and AC 9, which pass on
today's code as the plan expected). Each failure was on the advice text, for
example:

```
E  assert 'restore it ...sion control' not in "B17 docs/ca...grate' again"
E  assert 'docs/capabilities/auth changed after the run moved docs/capabilities/ov there' in "B17 docs/capabilities/ov: ... restore it as it was, or restore the project from version control, delete .tcw/tcw-migration-progress.yaml, and run 'tcw migrate' again"
E  AssertionError: error: .tcw/tcw-migration-progress.yaml: an unfinished 'tcw migrate': run 'tcw migrate' again in this project to finish it
E  assert 'first copy the whole project folder, ...' in "B17 .tcw/tcw-migration-progress.yaml: is not a progress record tcw migrate wrote ('project'); restore the project from version control, ..."
E  AttributeError: module 'tcw.migrate.execute' has no attribute 'advice'
```

### Step 2 — the advice, in one function

`tcw/migrate/execute.py`:

- The pieces `KEEP`, `NONE`, `REAPPLY`, `LOSE`, `WHOLE_FOLDER` and the texts
  `BEFORE`, `NEW`, `MOVED`, `WRITTEN`, `LAST_RESORT` are module constants,
  each piece written once and composed into the texts, as the spec's Design 2
  gives them.
- `advice(step, where, root, steps)` picks the text: a move by what is at its
  two places (old gone and new there: moved; both there: last resort;
  otherwise before); a deletion's waited-for file: last resort; otherwise, a
  file a phase A write left that this step depends on: written (new, below);
  else the first step in the whole record that touches the path decides
  between new (a write whose `expect` is `ABSENT`) and before.
- `_changed_blocker` takes `root` and the whole step list; `why` is built
  exactly as before. `run_local` and `_finish` take the whole list
  (`everything`) so that `follow` and `apply` pass phase A's steps too;
  `refusal` passes its whole `steps`.
- `tests/migrate/test_migrate_execute.py`: the one assertion of the old text
  now asserts `execute.BEFORE` for `docs/capabilities/x/meta.yaml`. Nothing
  else changed in that file.

### Step 3 — the unreadable record

`_unreadable` in `tcw/migrate/cli.py` now gives `WHOLE_FOLDER`, then restore
from version control (stopping if there is no commit from before migrating),
delete the record, run again, and `REAPPLY`. No test asserted the old text.

### Step 4 — `tcw validate`

`tcw/validate.py`: `STALE_MIGRATION`, and `_unfinished_migration(root)`,
which loads the record and asks `execute.refusal`; a B17 gives
`STALE_MIGRATION` followed by `report.blocker_line(blocker)` without its
code, so the text is `tcw migrate`'s own line, word for word (AC 6 compares
them character for character). An unreadable record, or an `OSError` while
hashing, keeps today's `UNFINISHED_MIGRATION`.
`python -c "import tcw.validate, tcw.migrate.execute"` succeeds.

## Records and documentation changed

- Capability `cli/migrate-a-tcw-3-x-project-to-tcw-4`
  (`docs/capabilities/cli/migrate-a-tcw-3-x-project-to-tcw-4/description.md`):
  the sentence from the spec's Capability changes, as `capabilities.yaml`
  declares. No taxonomy change.
- `docs/upgrading/migration-guide-3.X-to-4.0.0.md`: validate's new error; the
  B17 bullet rewritten as four numbered steps that keep the change, the last
  resort, and what to do when no commit holds the old content; the "Do not
  delete the progress record" bullet now copies the whole folder before
  restoring (it gave the same advice that loses work).
- `docs/guide/linking-and-validation.md`: a table row for the new finding.
- `docs/development/use-cases.md`: S-8's bullet gains the sentence.
- `docs/changelogs/upcoming/<folder>.md` (Fixed) and
  `docs/release-notes/upcoming/<folder>.md` (Fixes).
- Do not fire: `README.md`, `CONTRIBUTING.md`,
  `docs/development/documentation.md` (no new Markdown location),
  `docs/guide/jira.md`, `examples/*/README.md`, `skills/*/SKILL.md`,
  `skills/configure/references/*`. `grep -rn "restore it as it was\|delete
  the progress record" skills docs README.md` finds only this item's
  changelog entry, which quotes the old text.

## Verification

- Tests: `pytest tests/migrate tests/test_project_files_cli.py`: 494 passed.
  The whole suite, run once as CI runs it (bare `pytest` from the worktree's
  root, `-p no:cacheprovider -rf`): `2 failed, 9351 passed, 118 skipped in
  1443.89s`. Both failures were this change's own wording, caught by the
  project's guards: `tests/test_static_guards.py::test_no_git_word_outside_the_exempt_functions`
  (the word "commit" in the advice) and
  `tests/test_docs_describe_3_0.py::test_no_owned_document_uses_2x_vocabulary[docs/guide/linking-and-validation.md]`
  ("no longer" in the new table row). Fixed by rewording (below), then the
  touched files rerun: `pytest tests/migrate/test_stale_progress_advice.py
  tests/migrate/test_migrate_execute.py tests/test_static_guards.py
  tests/test_docs_describe_3_0.py tests/test_project_files_cli.py`:
  `318 passed in 59.79s`. The whole suite was not run a second time (the
  shared machine's limit of one full run).
- Mutations of `advice`, each against the test that should catch it:
  every write treated as new → AC 1 red; every write treated as before →
  AC 2 red; no phase A rule → the phase A test of AC 16 red; a move with
  both places gone sent to last resort → AC 15 red; KEEP naming only the
  last part of the path → AC 13 red. **One survived:** deciding new or
  before by the reporting step's own `expect` instead of the first step's
  leaves every test green. It survives because, with the phase A rule in
  place, no reachable state tells the two apart: a write the re-run walks
  that writes the path earlier is itself reported first (by `_foreseen`), so
  the reporting step is always the first walked step for its path. The
  first-step rule is kept, as the spec decides, since it is the safe one if
  that ever changes.
- QA scenarios by hand, with the real `tcw` CLI from the worktree's
  environment, on F-single-files (`tests/migrate/fixtures.py`) committed in
  git, interrupted by making `docs/capabilities/cli/z` read-only
  (script and full output:
  `/private/tmp/claude-501/s/809868401595/scratchpad/t159qa/qa.sh`, `out.txt`):
  - A read-only `docs/capabilities/cli/z` stops the run in phase C, before
    `.tcw/tcw-config.yaml` is written, so for scenarios 1 and 3 a second
    interruption was used: the project root made read-only, so the re-run
    writes phase C and D and stops at a deletion in the root
    (`delete tcw-config.local.yaml`).
  - Scenario 1, `.tcw/.gitignore` (written in phase A) edited: exit 3, the
    **written** advice. Followed (copied out keeping its path, the record's
    phase A text put back): exit 0, `changed: 10 files written, 0 moved,
    7 deleted`; the edit then re-applied by hand.
  - Scenario 2, `docs/capabilities/cli/z/meta.yaml` edited: exit 3, the
    **before** advice; the edit is still in the file.
  - Scenario 2b, that file deleted: exit 3, **before**, with "if it still
    exists" and "if you deleted … note that you did".
  - Scenario 3, stopped after `.tcw/tcw-config.yaml` was written, then it was
    edited: `tcw validate` exits 1 with `an unfinished 'tcw migrate' whose
    progress record does not match the project: .tcw/tcw-config.yaml: …`
    and the **new** advice; `tcw migrate` exits 3 with the same advice.
    Followed (copied out, removed): exit 0.
  - Scenario 4, nothing edited: `tcw validate` gives today's error; `tcw
    migrate` exits 0.

## What the plan or spec got wrong

- **AC 16 cannot pass as written, and the spec's case 6 gives advice that
  does not finish in the real `.tcw/.gitignore` case.** `plan_ignore` writes
  `.tcw/.gitignore` first in phase A and again in phase D. A re-run follows
  the record without phase A (`follow`), so after the advice **new** ("remove
  it, run again") the phase D write finds no file where it expects phase A's
  text, and refuses again with B17. The advice **before** fails the same way.
  What the record accepts there is the file exactly as phase A wrote it, and
  the record holds that text (every write's `text` is in it; only files the
  run *read* are held as digests). So a fifth text, **written**, was added:
  copy the file out, put it back exactly as the run wrote it, "that text is in
  `.tcw/tcw-migration-progress.yaml`, as the 'text' of the step whose 'write'
  is <path> and whose 'phase' is A", run again, re-apply. It applies when a
  phase A write of the path comes before the reporting step and the
  reporting step is not itself in phase A. AC 16 is tested twice: with the
  first write in a phase the re-run walks (advice **new**, followed, exit 0)
  and with it in phase A (advice **written**, followed, exit 0); QA
  scenario 1 confirmed the second on a real migration. The plan in the main
  checkout was not edited (this worktree's brief keeps edits out of it); its
  AC 16 bullet should say phase A gives **written**.
- The spec's NONE piece says the record "holds only digests of the files, not
  their contents". That is true of what the advice needs back in **before**
  and **moved** (files the run read), which is where NONE is used; it is not
  true of the files the run writes, which is what made **written** possible.
- The plan's `_advice` became the public `advice`, since `tcw validate`'s
  word-for-word comparison and the tests reach it.

- **The spec's wording breaks two of the project's guards.** User-facing
  messages may not name git ("commit"), outside listed functions; and owned
  documents may not say "no longer". So, in the code: "the commit or copy
  made before migrating" reads "version control or the copy made before
  migrating"; NONE reads "if neither version control nor a copy from before
  migrating holds it, stop here …"; the unreadable record's reads "if version
  control holds nothing from before migrating, stop here"; and validate's
  finding reads `an unfinished 'tcw migrate' whose progress record does not
  match the project:` instead of the spec's "no longer matches". Every
  phrase the acceptance criteria quote is otherwise unchanged.

## Autonomous decisions

Copied from the spec (decided at spec with two read-only advisors):

- **Q4 — Fold the unreadable record's advice into this item, though the
  request put it out of scope?** / Advisor 1: yes / Advisor 2: yes / Chosen:
  fold it in (Design 4) / Why: it has the same flaw and takes the same
  words; a second item would repeat this one.
- **Q5 — Is the advice safe to follow word for word?** / Both advisors: not
  as first drafted; seven changes, all adopted (Design 1 and 2) / Why: the
  advice is the one message whose literal reading must lose nothing:
  1. The last resort and the unreadable record copy the whole project
     folder, untracked files included.
  2. Per-file copies keep their path within the project, and every copy is
     kept until the migration and the re-applied changes are finished.
  3. "Redo" means re-applying the edit to the migrated file, never copying
     the old-format copy over it.
  4. A file deleted after the stop: "copy <path>, if it still exists", and
     note the deletion so it is made again at the migrated file.
  5. A move whose two places are both gone is **before**, not last resort.
  6. **New** or **before** is chosen by the first step that touches the path.
  7. Where the content the record needs back exists nowhere, the advice says
     to stop.

Made at implement, without the requester:

- **A file a phase A write left, found changed at a later step** / Options:
  (a) **new**, as the spec's AC 16 says; (b) **before**; (c) a fifth text
  pointing at the text the record holds; (d) make the re-run walk phase A
  again / Chosen: (c) / Why: (a) and (b) both lead to the same B17 again, so
  the advice could not be followed to the end; (d) would change what the run
  writes, which this item must not; the record already holds the exact text,
  so pointing at it lets the person finish without losing anything.
- **Where to point for that text** / Options: print the text inside the
  message; name the record and the step / Chosen: name the record and the
  step by its `write` and `phase` keys / Why: the text can be a whole
  `.gitignore` the person had before, too long for one message line.
- **Wording that the guards refuse** / Options: exempt `advice` and
  `_unreadable` in `tests/test_static_guards.py`; reword / Chosen: reword
  ("version control", "does not match") / Why: the meaning is the same, and
  an exemption would weaken a project-wide rule for a choice of words.
- **The guide's "Do not delete the progress record" bullet**, which advised
  restoring the project without copying it first / Chosen: bring it into line
  (copy the whole folder first, re-apply later changes) / Why: the same flaw
  as the B17 advice, in the same section; folding it in is cheaper than an
  item.
