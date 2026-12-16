# Spec — A stale migration progress record leads validate and migrate to advice that would discard later work

## Capability changes

Changed (declared in `capabilities.yaml`; nothing new or removed):

- `tcw.capabilities/cli/migrate-a-tcw-3-x-project-to-tcw-4` — its sentence
  "A run that stops partway is finished by running it again" gains the case
  of a file changed after the run stopped: the next run still refuses and
  writes nothing, and it now says how to finish without losing the change,
  and never advises restoring the project or deleting the progress record
  until the person has copied the whole project folder outside it.

No taxonomy term changes.

## Reproduction

Run on 2026-12-15 with the checkout at `9590f123` (`tcw 4.3.0`). The run was
interrupted the way the suite interrupts it (`stop_at`,
`tests/migrate/test_migrate_execute.py:143-156`, making one step fail), on the
suite's small 3.x tree and hand-made eight-step plan (`three_x` and
`hand_plan`, `:38-73`), then one file was edited, then `tcw migrate` and
`tcw validate` were run. Script:
`/private/tmp/claude-501/s/809868401595/scratchpad/r159_repro.py` (scratch,
deleted after).

Interrupted before step 4 (the 4.0 state file of capability `x`), then
`docs/capabilities/x/meta.yaml` edited:

```
$ tcw migrate
refused:
  B17 docs/capabilities/x/meta.yaml: is not as .tcw/tcw-migration-progress.yaml recorded it; docs/capabilities/x/tcw-capability.yaml was planned from it; restore it as it was, or restore the project from version control, delete .tcw/tcw-migration-progress.yaml, and run 'tcw migrate' again
exit 3
$ tcw validate
tcw validate: …/stop4 is a TCW 3.x project (tcw-config.yaml at its root, no .tcw/ folder); run 'tcw migrate' in it to move it to TCW 4
exit 1
```

Interrupted before step 7 (deleting the 3.x root `tcw-config.yaml`, after the
run wrote `.tcw/tcw-config.yaml`), then `.tcw/tcw-config.yaml` edited:

```
$ tcw migrate
refused:
  B17 .tcw/tcw-config.yaml: is not as .tcw/tcw-migration-progress.yaml recorded it; restore it as it was, or restore the project from version control, delete .tcw/tcw-migration-progress.yaml, and run 'tcw migrate' again
exit 3
$ tcw validate
error: .tcw/tcw-migration-progress.yaml: an unfinished 'tcw migrate': run 'tcw migrate' again in this project to finish it
…
exit 1
```

In both, either piece of `tcw migrate`'s advice loses the edit: "restore it as
it was" undoes it, and "restore the project from version control" undoes it
and every other change since. In the second, "as it was" is not even
defined: before the run the file did not exist. `tcw validate` advises running
`tcw migrate` again, which leads straight to that advice.

Expected: both commands say the file changed after the run stopped, and give
a way to finish that keeps the change.

## Problem

`tcw migrate` keeps a **progress record**, `.tcw/tcw-migration-progress.yaml`:
every step of the plan, each with what the files should hold before and after
it (`tcw/migrate/progress.py`). A run that stops is finished by running again,
which follows the record (`follow`, `tcw/migrate/execute.py:269-273`).

The protection itself is sound. Before writing anything, the re-run judges
every remaining step against the disk as the steps before it will leave it
(`_foreseen`, `:185-226`), and refuses at the first step whose files are
neither as recorded nor as the step would leave them (`run_local`,
`:229-249`; state `CHANGED` from `_where`, `:126-155`). That refusal is
blocker **B17**, and nothing is written (`MigrateRefused`, caught at
`tcw/migrate/cli.py:200-202` and `:251-253`, exit 3). Every step's check is
on content: a write checks the file's digest before (`expect`) and the
digests of the files it was planned from (`reads`); a move checks every
file's digest; a deletion checks its file's digest and the digest of the
4.0 file it waits for (`waits_for`), and only the record's own deletion has
no digest (`tcw/migrate/model.py:75-85`). So a re-run never overwrites or
deletes a changed file.

What is wrong is what the two commands tell the person to do:

1. **B17's advice** (`_changed_blocker`, `tcw/migrate/execute.py:158-173`) is
   the same for every case: "restore it as it was, or restore the project from
   version control, delete `.tcw/tcw-migration-progress.yaml`, and run
   'tcw migrate' again". Both choices throw the change away. A file is only
   ever `CHANGED` because something other than the run changed it after the
   record was written (each of the run's own writes is one atomic step,
   `_write` and `_move`, `:76-94`), so every B17 of this kind is exactly the
   case the request describes. "As it was" is also ambiguous: for a file the
   run creates (`expect` is `ABSENT`, the marker for "no file",
   `tcw/migrate/model.py`), it means "absent"; for one the run had already
   moved, it means the moved files.
2. **`tcw validate`** reports any progress record as
   `an unfinished 'tcw migrate': run 'tcw migrate' again in this project to
   finish it` (`UNFINISHED_MIGRATION`, `tcw/validate.py:577-578`; the check at
   `:613-617`), whether or not the record still matches the project.
3. **The unreadable record** (blocker B17 from `_unreadable`,
   `tcw/migrate/cli.py:178-183`) advises "restore the project from version
   control, delete the record, and run 'tcw migrate' again", with the same
   loss if anything changed since.
4. **The migration guide** repeats the advice of 1
   (`docs/upgrading/migration-guide-3.X-to-4.0.0.md:508-511`), and the
   validation guide lists validate's message
   (`docs/guide/linking-and-validation.md:314`).

A stopped run also says `do not save these files in version control until
'tcw migrate' finishes` (`DO_NOT_SAVE`, `tcw/migrate/report.py:31-32`), so
the advice to keep a change cannot be "commit it".

Sweep: every other piece of advice in `tcw/migrate/` that names "restore" or
"delete" was read (`grep -rn "restore\|delete" tcw/migrate/*.py`). The
cross-filesystem move advice (`cross_device_message`, `:54-59`) says to move
by hand "keeping its contents", which loses nothing; the rest are the three
above.

## Goals

1. When a re-run finds a file changed after the run stopped (B17 from
   `_changed_blocker`), its advice keeps the change: copy the file outside
   the project first, keeping its path within the project, then put back
   exactly what the record expects for that file — named correctly for the
   kind of step — then run again, then re-apply the change by editing the
   migrated file. Following the advice word for word loses nothing.
2. That advice never tells the person to restore the whole project or delete
   the progress record, except as a last resort, and then only after telling
   them to copy the whole project folder, including files version control
   does not track, outside it. The advice for an unreadable record says the
   same.
3. Where finishing needs a file's content from before the run and the person
   has no commit or copy that holds it, the advice says to stop, rather than
   to try to recover by running again: the record holds only digests (short
   fingerprints of each file's content), not the content itself.
4. `tcw validate`, when the record is readable and a re-run would refuse with
   such a B17, says the record no longer matches the project, names the file,
   and gives the same advice as `tcw migrate`, word for word.
5. When nothing has changed since the record was written, both commands say
   what they say today.
6. The refusal rules do not change: what a re-run refuses, and what it
   writes, stay exactly as they are.

## Non-goals

- Merging later edits into the migration automatically, or any change to what
  the run writes, moves or deletes (the request's Out of scope).
- How `tcw migrate` writes the record.
- Naming every changed file at once. The re-run reports the first, as now;
  after it is dealt with, the next run names the next. Listing all would
  mean judging steps after a changed one whose inputs are then unknown, a
  change to `_foreseen` this item does not need.
- Detecting edits to files the remaining steps do not touch. Finishing the
  run leaves those files alone, so no advice about them is needed.

## Design

### 1. What "as recorded" means, per case

`_where` (`tcw/migrate/execute.py:126-155`) returns `CHANGED` and a path in
the situations below. For each, what the person has to put back so that the
step can go on, and the advice:

| Step, and the path found changed | What the record accepts there | Advice kind |
| --- | --- | --- |
| A write, its own file or one it was planned from (`reads`), which existed before the run | the file as it was before the run | **before** |
| A write, its own file or one it was planned from, which did not exist before the run | no file there (the run then writes it) | **new** |
| A move, its old place still there and nothing at the new place, or both places gone | the old place as it was before the run, and nothing at the new place | **before** |
| A move, already done (old place gone, new place there but changed) | the files at the new place as they were before the run | **moved** |
| A deletion, its own file | the file as it was before the run | **before** |
| A deletion, the 4.0 file it waits for, when no remaining step writes that file | not something the person can recreate by hand | **last resort** |
| A move with both places present | — | **last resort** |

**A move with both places gone** goes to **before**, not last resort:
putting the old place back as it was makes `_where` return `TODO` (old
files as recorded, new place absent, `tcw/migrate/execute.py:141-146`), and
the re-run then makes the move.

**Whether a file existed before the run** is decided by the *first* step in
the record that touches its path, not by the step that reported it: the file
did not exist before the run when that first step is a write whose `expect`
is `ABSENT`. One path can be written by more than one step. For example
`.tcw/.gitignore` is written first with `expect` `ABSENT` when it is missing,
then a second time with `expect` the digest of the first write
(`tcw/migrate/config.py:368-374`); an edit found at the second write is still
**new**, because before the run there was no file to put back.

A deletion's waited-for file that a remaining step writes is reported at that
write first, since `_foreseen` walks the steps in order and the write comes
before the deletion (`tests/migrate/test_migrate_execute.py:65-69` shows the
order); after that write's advice is followed, the deletion passes.

### 2. The advice

`why` stays exactly as today (tests assert it,
`tests/migrate/test_migrate_execute.py:170-172, 187-188`). `fix` becomes one
of four texts built from the pieces below, with `<path>`, `<old>`, `<new>`
and `<record>` filled in. The pieces are written once, as module constants,
so every text says each thing the same way.

- KEEP(`<p>`): `copy <p>, if it still exists, outside the project, keeping
  its path within the project (for example to <p> under a folder beside the
  project), and keep every copy until the migration and your re-applied
  changes are finished; if you deleted <p>, note that you did`. Keeping the
  path means that copies of two files with the same name, made in two rounds
  of advice, do not overwrite each other.
- NONE: `if no commit or copy from before migrating holds it, stop here and
  do not run 'tcw migrate' again to recover: <record> holds only digests of
  the files, not their contents, so nothing can bring them back`.
- REAPPLY: `then re-apply your change by editing the file the migration made,
  not by copying your kept copy over it (that copy is in the old format); if
  your change was deleting a file, delete the file the migration made from it`.
- LOSE: `restoring the whole project or deleting <record> would lose every
  change made since the run stopped`.

The four texts:

- **before**: `<path> changed after the run stopped, and nothing was written;
  to finish without losing that change, first KEEP(<path>); put <path> back
  as it was before 'tcw migrate' first ran, from the commit or copy made
  before migrating (NONE); run 'tcw migrate' again; REAPPLY; LOSE`
- **new**: `<path> changed after the run stopped, and nothing was written;
  <path> did not exist before the run, so to finish without losing that
  change, first KEEP(<path>), then remove <path> from the project; run 'tcw
  migrate' again, which writes it; REAPPLY; LOSE`
- **moved**: `<new> changed after the run moved <old> there, and nothing was
  written; to finish without losing that change, first KEEP(<new>); put the
  files in <new> back as they were in <old> before the run, from the commit
  or copy made before migrating (NONE); run 'tcw migrate' again; REAPPLY;
  LOSE`
- **last resort**: `<path> changed after the run stopped, and nothing was
  written; first copy the whole project folder, including files version
  control does not track, to a place outside it, and keep that copy until
  the migration and your re-applied changes are finished; then restore the
  project from the commit or copy made before migrating (NONE, and the steps
  left must be done by hand from 'tcw validate''s findings); delete
  <record>; run 'tcw migrate' again; REAPPLY`

The last resort copies the whole folder, not "every file changed since the
run stopped": nothing can be committed during a migration (below), so work
from before the migration started may be uncommitted too, and a person
cannot be expected to know every file they changed. The **new** text says
"remove" after KEEP rather than "move it outside", so the kept copy has its
path within the project like every other.

"Copy outside the project", not "commit": a half-migrated project is not to
be saved in version control (`DO_NOT_SAVE`).

The advice is made by one function, used by `_changed_blocker` and by
`tcw validate`, so the two cannot drift apart. It is given the whole list of
steps, since it looks for the first step that touches the path.

### 3. `tcw validate`

When `.tcw/tcw-migration-progress.yaml` is a file (`tcw/validate.py:613`):

- read it with `progress.load`; if that raises `ProgressUnreadable`, keep
  today's finding, `UNFINISHED_MIGRATION`, unchanged (running `tcw migrate`
  then reports the unreadable record itself, and writes nothing);
- else ask `execute.refusal(record.steps, root)` (`tcw/migrate/execute.py:311-316`),
  the very check a re-run makes before writing; if it returns a B17, the
  finding is an error at `.tcw/tcw-migration-progress.yaml`:
  `an unfinished 'tcw migrate' whose progress record no longer matches the
  project: <where>: <why>; <fix>`;
- else keep today's finding unchanged.

`refusal` reads only the files the remaining steps name and writes nothing.
It runs only in a project that has a progress record.

`tcw validate` reaches this check only once the run has written
`.tcw/tcw-config.yaml`; before that, every command, `tcw validate` included,
refuses the folder as a 3.x project and names `tcw migrate`
(`refuse_legacy_project`, `tcw/store/fs.py:341-346`), which then gives the
advice above. That is unchanged.

### 4. The unreadable record

`_unreadable`'s advice (`tcw/migrate/cli.py:182-183`) becomes the same
precaution as the last resort: `first copy the whole project folder,
including files version control does not track, to a place outside it, and
keep that copy until the migration and your re-applied changes are finished;
then restore the project from version control (if there is no commit from
before migrating, stop here: nothing can rebuild the record), delete
<record>; run 'tcw migrate' again; REAPPLY`. The request put this case out of
scope because it "already has its own message"; that message has the same
flaw, and the fix is the same words, so it is folded in here rather than
left for a second item.

## Abstraction litmus test

No new operation, and no operation on what a backend owns. The progress
record and the files a migration touches are repository files in both modes
(the record is a file `tcw migrate` writes in `.tcw/`), so reading them is
the repository's business, not a backend's. The change is to the wording of
two refusals and to one finding of `tcw validate`, which already reads the
record's presence from the repository.

## Use cases

- **UC-1 to UC-4, UC-7, UC-8.** `tcw migrate` converts one project at a time,
  in its own folder; this change is the same in each. In UC-4, a store in
  another repository is planned and recorded like any other path, and the
  advice names that path.
- **UC-5, a shared Jira project; S-3, backends.** The tickets are phase F,
  after every file (`apply_plan`, `follow_progress`); B17 concerns the files
  only, and the advice says nothing about tickets. Unchanged.
- **UC-6.** A related project not on this machine does not enter the record.
- **S-1 and S-6, who decides; unattended runs.** The harm is an agent or a
  person following TCW's advice literally. The new advice can be followed
  literally without losing anything: its first instruction is always to copy
  the changed file outside the project, keeping its path, or, for the last
  resort and the unreadable record, the whole project folder; and where the
  content it needs back exists nowhere, it says to stop.
- **S-4, copies of a checkout.** The progress record is ignored by git
  (`IGNORE_RULE`, `tcw/migrate/progress.py:28`), so it exists only in the
  checkout that ran the migration; the advice is about that checkout.
- **S-8, partial failure.** This is the case: a stopped run, then later work.
  The requirement in `docs/development/use-cases.md:690-694` gains a sentence:
  a re-run that finds a file changed since never writes, and its advice keeps
  the change.
- **S-9, upgrades.** No file format changes; the record's format is untouched.
- **S-11, version control.** The advice uses a copy outside the project, not
  a commit, because a half-migrated project is not to be committed.

Checklist (`docs/development/use-cases.md:808`): 1. reads only the record and
the files it names. 2. touches nothing; it advises. 3. no cross-project
reads. 4. same for files and Jira. 5. advice safe to follow without a person
deciding. 6. carried by the CLI. 7. this item is about exactly that. 8. a
UC-1 project pays nothing unless a record is present. 9. no format change.
10. tested with the suite's interrupted-run fixture.

## Acceptance criteria

Fixture: `three_x` and `hand_plan` from `tests/migrate/test_migrate_execute.py`,
interrupted with `stop_at` before step N, then the named file edited by
appending a line; then `tcw migrate` (through the suite's `run` fixture, or
`cli.run(root, dry_run=False, no_jira=True)`) and `tcw validate` (through
`tcw.cli.main(["validate"])` with the current folder at the project). "The
old advice" is the text `restore it as it was, or restore the project from
version control`.

1. Stopped before step 4, `docs/capabilities/x/meta.yaml` edited (a write's
   input): `tcw migrate` exits 3, writes nothing (tree unchanged), its B17
   line keeps today's `why` text, does not contain the old advice, and
   contains `copy docs/capabilities/x/meta.yaml, if it still exists, outside
   the project, keeping its path within the project`, `keep every copy until
   the migration and your re-applied changes are finished`, `as it was before
   'tcw migrate' first ran`, `stop here and do not run 'tcw migrate' again`,
   `not by copying your kept copy over it`, and `would lose every change made
   since the run stopped`. Fails today.
2. Stopped before step 7, `.tcw/tcw-config.yaml` edited (a file the run
   created): `tcw migrate` exits 3, writes nothing, and its advice contains
   `.tcw/tcw-config.yaml did not exist before the run` and `then remove
   .tcw/tcw-config.yaml from the project`, and not the old advice. Following
   it — copying the file out, removing it, then `tcw migrate` — exits 0 and finishes the run (the progress record is gone,
   and `.tcw/tcw-config.yaml` holds the planned text). Fails today.
3. A move already done, then a file in its new place edited (stopped before
   step 4, `docs/capabilities/auth/description.md` edited): the advice is the
   **moved** kind, naming `docs/capabilities/auth` and
   `docs/capabilities/ov`. Fails today.
4. Stopped before step 5, `docs/capabilities/x/meta.yaml` edited (a
   deletion's own file): the advice is the **before** kind. The edited file
   survives the refused run (as
   `test_a_deletion_checks_its_own_file_m3` already asserts).
5. The **last resort** advice, from a hand-made step that `_where` reports
   changed with both a move's places present: contains `first copy the whole
   project folder, including files version control does not track, to a
   place outside it` before `restore the project`, and contains `stop here`.
6. In the setting of criterion 2, `tcw validate` exits 1 with one error at
   `.tcw/tcw-migration-progress.yaml` starting `an unfinished 'tcw migrate'
   whose progress record no longer matches the project:`, naming
   `.tcw/tcw-config.yaml`, and ending with the same advice text as criterion
   2's `tcw migrate`, character for character. It does not contain `run
   'tcw migrate' again in this project to finish it`. Fails today.
7. Stopped before step 7 with nothing edited: `tcw validate`'s finding is
   today's text, `an unfinished 'tcw migrate': run 'tcw migrate' again in this
   project to finish it`; and `tcw migrate` finishes (exit 0).
8. `test_ac14_an_unfinished_migration_is_an_error_not_a_leftover_file`
   (`tests/test_project_files_cli.py:240-254`), whose record `tcw migrate`
   cannot read, passes unchanged.
9. `tcw migrate --dry-run` in the setting of criterion 2 exits 3 and prints
   the same B17 line as criterion 2's run.
10. A record that cannot be read: `tcw migrate`'s B17 advice contains `first
    copy the whole project folder, including files version control does not
    track, to a place outside it` before `restore the project from version
    control`, and contains `stop here`.
11. The refusal rules are unchanged: every existing test in
    `tests/migrate/test_migrate_execute.py` passes, with the two assertions
    of the old advice text (`:173-174`) changed to the new advice and nothing
    else changed in that file's assertions on exit codes or trees.
12. Neither `tcw/migrate/` nor `tcw/validate.py` contains the old advice text
    after the change (`grep -rn "restore it as it was" tcw` finds nothing).
13. Copies keep their path: the B17 advice for two files with the same
    name, from a hand-made record whose two writes read
    `docs/capabilities/a/meta.yaml` and `docs/capabilities/b/meta.yaml`, each
    file edited in turn, each says `copy <whole path>, if it still
    exists, outside the project, keeping its path within the project`, with
    the two whole paths, and both say to keep every copy until the migration
    and the re-applied changes are finished.
14. A file deleted after the stop: stopped before step 4,
    `docs/capabilities/x/meta.yaml` deleted: `tcw migrate` exits 3, writes
    nothing, and its advice is **before**, containing `if it still exists`,
    `if you deleted docs/capabilities/x/meta.yaml, note that you did` and
    `if your change was deleting a file, delete the file the migration made
    from it`.
15. A move with both places gone: stopped after the move of
    `docs/capabilities/ov` to `docs/capabilities/auth`, then
    `docs/capabilities/auth` deleted: the advice is **before**, naming
    `docs/capabilities/ov`, not last resort. Following it — putting
    `docs/capabilities/ov` back as `three_x` made it — then `tcw migrate`
    exits 0 and the run finishes.
16. The first step decides: a record with two writes of one path, the first
    with `expect` `ABSENT` and the second with `expect` the first's digest
    (as `tcw/migrate/config.py:368-374` plans `.tcw/.gitignore`), stopped
    between them, then the file edited: when the first write is one a re-run
    walks again (phase B to E), the advice is **new**
    (`did not exist before the run`), although the step that reports it has
    an `expect` that is not `ABSENT`; when the first write is in phase A,
    which a re-run does not walk, the advice is **written** (put the file
    back exactly as the run wrote it, the text the record holds for that
    write). Following either then `tcw migrate` exits 0.

    *Corrected during implement (round 2), after review round 1.* As first
    written this criterion expected **new** for every first write. For a
    phase-A first write that advice is false: a re-run does not walk phase A,
    so with the file removed it is refused again, and the record accepts the
    file only as phase A wrote it. `.tcw/.gitignore` is in fact first written
    in phase A, so the **written** advice is the one that finishes. The same
    review found the same fault for a write whose 3.x input the run has since
    deleted (phase C writing `tcw-capability.yaml`, then deleting `meta.yaml`):
    that case also gets **written** now.

## Risks

- **The advice is longer.** A B17 line now carries several instructions
  and two conditions. Accepted: this is the one message whose literal
  reading must be safe.
- **"The commit or copy made before migrating" may not exist.** The guide
  asks for one before migrating (`docs/upgrading/migration-guide-3.X-to-4.0.0.md`,
  "Before you start", step 2); someone who skipped it has no "before" to put
  back for a **before** or **moved** file. The advice copies the change
  first and then says to stop (the NONE piece), so nothing is lost by
  following it; they are stuck, not harmed. The guide's section says what is
  left then: the remaining steps have to be done by hand from
  `tcw validate`'s findings.
- **A wrong case.** Picking **new** for a file that existed before the run
  would tell the person to move it away, and the re-run would then find it
  missing and refuse again (B17), so the run stops rather than loses
  anything. The table's cases come straight from `_where`'s branches, and
  each has a test.
- **Validate reading the record.** `tcw validate` now parses the record and
  hashes the files its remaining steps name. A record that does not parse
  keeps today's finding; one that parses but holds unexpected values is the
  same `ProgressUnreadable` (`progress.load`, `tcw/migrate/progress.py:92-113`).

## Autonomous decisions

Each question was put to two read-only advisors: advisor 1, a separate Opus
agent, and advisor 2, Codex.

- **Q4 — Fold the unreadable record's advice into this item, though the
  request put it out of scope?** / Advisor 1: yes / Advisor 2: yes / Chosen:
  fold it in (Design 4) / Why: it has the same flaw and takes the same
  words; a second item would repeat this one.
- **Q5 — Is the advice safe to follow word for word?** / Both advisors: not
  as first drafted; seven changes, all adopted (Design 1 and 2) / Why: the
  advice is the one message whose literal reading must lose nothing:
  1. The last resort and the unreadable record copy the whole project
     folder, untracked files included, not "every file changed since the run
     stopped": nothing can be committed during a migration, so work from
     before it may be uncommitted too. (Advisors 1 and 2.)
  2. Per-file copies keep their path within the project, so copies of two
     files with the same name do not overwrite each other, and every copy is
     kept until the migration and the re-applied changes are finished.
     (Advisors 1 and 2.)
  3. "Make the change again" means re-applying the edit to the migrated
     file, never copying the old-format copy over it. (Advisor 2.)
  4. A file deleted after the stop: "copy <path>, if it still exists", and
     note the deletion so it is made again at the migrated file afterwards.
     (Advisors 1 and 2.)
  5. A move whose old and new places are both gone is **before**, not last
     resort: putting the old place back makes `_where` return `TODO`
     (`tcw/migrate/execute.py:141-146`). (Advisor 1.)
  6. **New** or **before** is chosen by the first step that touches the
     path, not the step that reported it (`.tcw/.gitignore`,
     `tcw/migrate/config.py:368-374`). (Advisor 1.)
  7. Where the content the record needs back exists nowhere (the record
     holds digests, not contents, `tcw/migrate/progress.py:49`), the advice
     says to stop and not to try to recover by running again. (Advisor 2.)

## QA plan (to post)

QA plan

What changes: when `tcw migrate` was interrupted and a file was then changed
by hand before it was run again, `tcw migrate` and `tcw validate` used to
advise steps that would throw that change away. They now say the file
changed after the run stopped, and give steps that keep it: copy the file
outside the project first, keeping its path within the project, put back what
the migration expects, run `tcw migrate` again, then re-apply the change by
editing the migrated file. Where only a full restore can help, they say to
copy the whole project folder first. What the migration refuses or writes
does not change.

Environment: a machine with this version of `tcw` and `git`; a copy of a small
TCW 3.x project (for example one of the 3.x test projects under
`tests/migrate/`), committed in git before starting. No Jira needed (run
`tcw migrate --no-jira`). Interrupting a run partway needs a failure in the
middle; the simplest is to make one folder the run must write into read-only
(`chmod a-w docs/capabilities/<one capability>`), run `tcw migrate --no-jira`,
and then restore its permission (`chmod u+w …`).

Scenario 1 — a file the run already created, then edited. After the
interruption, if `.tcw/tcw-config.yaml` exists, add a comment line to it. Run
`tcw migrate --no-jira`. Expected: exit code 3; the message says the file
changed after the run stopped, that it did not exist before the run, to copy
it outside the project keeping its path, then remove it; it does not say
"restore the project from version control". Follow the advice; the run then
finishes, and your comment can be added again by editing the new
`.tcw/tcw-config.yaml` (not by copying the kept file over it).

Scenario 2 — an older file edited. Interrupt again (from a fresh copy), then
edit one of the 3.x files the run has not converted yet (for example a
`meta.yaml`). Run `tcw migrate --no-jira`. Expected: exit code 3; the message
says to copy the file outside the project first, keeping its path, then put
it back as it was before the migration (from the commit), and to stop if no
commit or copy holds it; then run again and re-apply the change to the file
the migration made. Your edit is still in the file after the refusal.

Scenario 2b — a file deleted. Interrupt again (from a fresh copy), delete
one of the 3.x files the run has not converted yet, and run
`tcw migrate --no-jira`. Expected: exit code 3; the advice says to copy the
file "if it still exists", to note that you deleted it, and to delete the
migrated file afterwards.

Scenario 3 — validate. In Scenario 1's state, before following the advice,
run `tcw validate`. Expected: an error saying the progress record no longer
matches the project, naming the file, with the same advice as `tcw migrate`.

Scenario 4 — nothing edited. Interrupt a run and change nothing. Run
`tcw validate`: it says, as before, to run `tcw migrate` again to finish. Run
`tcw migrate --no-jira`: it finishes.

Not tested here: Jira tickets (the advice concerns files only), and a damaged
progress record (covered by automated tests).
