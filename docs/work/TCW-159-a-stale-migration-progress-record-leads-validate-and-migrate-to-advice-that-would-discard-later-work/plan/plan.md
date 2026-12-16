# Plan — A stale migration progress record leads validate and migrate to advice that would discard later work

Spec: [`../spec/spec.md`](../spec/spec.md). Each step leaves the whole suite
passing. Run the suite as CI runs it, with bare `pytest` from the checkout's
root. No step changes what `tcw migrate` refuses or writes: only the `fix`
text of blockers and one finding of `tcw validate`. The existing tests of the
refusals (`tests/migrate/test_migrate_execute.py`) are the guard for that, and
only the two lines that assert the old advice text change.

## Step 1 — Tests, failing

Files created: `tests/migrate/test_stale_progress_advice.py`.

Import `three_x`, `hand_plan`, `stop_at`, `tree`, the `run` fixture and
`Ran` from `tests/migrate/test_migrate_execute.py` (the `run` fixture by
re-declaring it as that module does, or with
`from tests.migrate.test_migrate_execute import run  # noqa: F401` so pytest
finds it). A helper `validate(root, monkeypatch, capsys) -> Ran` runs
`tcw.cli.main(["validate"])` with `monkeypatch.chdir(root)`.
`OLD = "restore it as it was, or restore the project from version control"`.

One test per spec criterion:

- AC 1: `stop_at(…, stopped_before=4)`; append `"# later\n"` to
  `docs/capabilities/x/meta.yaml`; `again = run(root)`: code 3, `tree` unchanged,
  today's `why` text present (copy the assertion at
  `test_migrate_execute.py:170-172`), `OLD` absent, and every phrase the
  spec names present.
- AC 2: `stopped_before=7`; append to `.tcw/tcw-config.yaml`; code 3, `OLD`
  absent, `.tcw/tcw-config.yaml did not exist before the run` and `then
  remove .tcw/tcw-config.yaml from the project` present. Then follow it
  literally: copy the file to `tmp_path / "kept" / ".tcw/tcw-config.yaml"`,
  delete it from the project, `run(root)` again: code 0, `(root / progress.PROGRESS).exists()` is False,
  `(root / ".tcw/tcw-config.yaml").read_text() == CONFIG_4`, and the kept
  copy still holds the appended line.
- AC 3: `stopped_before=4`; append to `docs/capabilities/auth/description.md`;
  the advice contains `docs/capabilities/auth changed after the run moved
  docs/capabilities/ov there`.
- AC 4: `stopped_before=5`; append to `docs/capabilities/x/meta.yaml`; the
  advice contains `as it was before 'tcw migrate' first ran`, and the file
  still holds the appended line.
- AC 5: call `execute._changed_blocker` (or the new advice function, Step 2)
  with a `Move("a", "b", "B", (("", "0"),))` in a `tmp_path` where both `a`
  and `b` exist; its `fix` contains `first copy the whole project folder,
  including files version control does not track, to a place outside it`
  before `restore the project`, and `stop here`.
- AC 6: AC 2's setting, before following the advice: `validate(...)` exits 1;
  exactly one line starts `error: .tcw/tcw-migration-progress.yaml: an
  unfinished 'tcw migrate' whose progress record no longer matches the
  project:`; it contains `.tcw/tcw-config.yaml`; the text after the last `; `
  that begins the advice equals the `fix` of the B17 that `run(root)` prints
  (compare `refusal(...)`'s `fix` with the line's tail); `run 'tcw migrate'
  again in this project to finish it` absent.
- AC 7: `stopped_before=7`, nothing edited: `validate(...)` prints today's
  finding exactly; then `run(root)` exits 0.
- AC 9: AC 2's setting; `run(root, dry_run=True)` exits 3, and its B17 line
  equals the one `run(root)` prints.
- AC 10: write a progress record without `project` (as
  `test_a_record_without_a_field_is_b17` does, `:344-354`); `run(root)`'s
  advice contains `first copy the whole project folder, including files
  version control does not track, to a place outside it` before `restore the
  project from version control`, and `stop here`.
- AC 13: a hand-made record (`progress.save` of a `Plan` with two `Write`
  steps, `docs/capabilities/a/tcw-capability.yaml` reading
  `docs/capabilities/a/meta.yaml` and `docs/capabilities/b/tcw-capability.yaml`
  reading `docs/capabilities/b/meta.yaml`, both `meta.yaml` files present);
  edit `a/meta.yaml`, take `run(root)`'s advice; restore it, edit
  `b/meta.yaml`, take the advice again. Each contains `copy
  docs/capabilities/<a or b>/meta.yaml, if it still exists, outside the
  project, keeping its path within the project` and `keep every copy until`.
- AC 14: `stopped_before=4`; delete `docs/capabilities/x/meta.yaml`; code 3,
  `tree` unchanged, the advice is **before** and contains `if it still
  exists`, `if you deleted docs/capabilities/x/meta.yaml, note that you did`
  and `if your change was deleting a file, delete the file the migration made
  from it`.
- AC 15: `stopped_before=4` (the move of `ov` to `auth`, step 2, is done);
  `shutil.rmtree(root / "docs/capabilities/auth")`; the advice is **before**
  and names `docs/capabilities/ov`, and does not contain `whole project
  folder`. Then recreate `docs/capabilities/ov` with `three_x`'s two files
  and `run(root)`: code 0, the record gone, `docs/capabilities/auth` holding
  both files.
- AC 16: a hand-made record with `Write(".tcw/.gitignore", "A", ABSENT,
  "one\n", ("C1",))` then `Write(".tcw/.gitignore", "D", digest("one\n"),
  "one\ntwo\n", ("C1",))`, as `tcw/migrate/config.py:368-374` plans them;
  write `.tcw/.gitignore` as `"one\n"` (the first step done), append a line,
  `run(root)`: the advice is the "written" kind — put the file back exactly
  as the run wrote it (the progress record holds that text). Follow it,
  `run(root)` again: code 0, the file holds `"one\ntwo\n"`.
  (Corrected during implement round 1: as first written, this bullet expected
  the "did not exist before the run" advice, but a re-run does not repeat
  phase A, so removing the file leads to the same refusal again. See
  implement round 1.)

Done when: the file runs; AC 1, 2, 3, 4, 5, 6, 9, 10, 13, 14, 15 and 16 fail
on the advice text (the "follow it" halves of AC 2, 15 and 16 are not
reached), and AC 7 passes already. Record
the failing output in the implement round.

## Step 2 — The advice, in one function

Files changed: `tcw/migrate/execute.py`, `tests/migrate/test_migrate_execute.py`.

- In `tcw/migrate/execute.py`, add `_advice(step: Step, where: str, root:
  Path, steps: list[Step]) -> str` returning the spec's Design 2 text for
  the case of Design 1's table, decided as follows:
  - `Write` (`where` is `step.path` or one of `step.reads`): find the first
    step in `steps` that touches `where` (a `Write` whose `path` is `where`,
    a `Move` whose `old` or `new` is `where` or holds it, a `Delete` whose
    `path` is `where`). When that first step is a `Write` with `expect ==
    ABSENT` → **new**; otherwise → **before**. The reporting step's own
    `expect` does not decide.
  - `Move` (`where == step.old`): old place absent
    (`_files_of(resolve(root, step.old)) is None`) and new place present →
    **moved**, with `<old>` `step.old` and `<new>` `step.new`; old place
    present and new place absent, or both absent → **before** (naming
    `step.old`); both present → **last resort**.
  - `Delete`: `where == step.path` → **before**; `where == step.waits_for` →
    **last resort** (the spec's table: reached only when no remaining step
    writes that file).
  Write the pieces KEEP, NONE, REAPPLY and LOSE and the four texts as module
  constants with `{path}`, `{old}`, `{new}` and `{record}` fields and
  `.format` them, so the tests can import them and the unreadable record's
  advice (Step 3) reuses REAPPLY and NONE's wording.
- `_changed_blocker(step, where)` (`:158-173`) gains `root: Path` and
  `steps: list[Step]` parameters and sets `fix = _advice(step, where, root,
  steps)`; `why` is built exactly as now. Update its callers: `run_local`
  (`:236`, `:242`) and `refusal` (`:316`), passing the `root` and the whole
  `steps` list each already has (the whole list, not the remaining steps,
  so the first step touching a path is found even when it is done).
- In `tests/migrate/test_migrate_execute.py`, change the assertion at
  `:173-174` from the old advice to the **before** text for
  `docs/capabilities/x/meta.yaml` (import the constant). Change nothing
  else in the file.

Done when: AC 1-5, 9 and 13-16 of Step 1 pass, `pytest tests/migrate`
passes, and `grep -rn "restore it as it was" tcw` finds nothing. Spec AC 1-5,
9, 11, 13-16.

## Step 3 — The unreadable record

Files changed: `tcw/migrate/cli.py`.

- `_unreadable` (`:178-183`): its `fix` becomes the spec's Design 4 text:
  copy the whole project folder, untracked files included, outside it and
  keep it; restore from version control, or stop if there is no commit from
  before migrating; delete {progress.PROGRESS}; run 'tcw migrate' again; and
  REAPPLY (imported from `tcw/migrate/execute.py`).
- Check whether any test asserts the old `_unreadable` text
  (`grep -rn "restore the project from version control, delete" tests`); if
  one does, change that assertion to the new text and nothing else.

Done when: AC 10 passes, and `pytest tests/migrate`. Spec AC 10.

## Step 4 — `tcw validate`

Files changed: `tcw/validate.py`.

- Beside `UNFINISHED_MIGRATION` (`:577-578`), add `STALE_MIGRATION = "an
  unfinished 'tcw migrate' whose progress record no longer matches the
  project: "`.
- In the block at `:612-617`, when `(project_root / PROGRESS).is_file()`:
  import `progress` and `execute` from `tcw.migrate` inside the block (as
  `PROGRESS` is imported now, so a project without a record loads nothing
  more); `try: record = progress.load(project_root)` `except
  progress.ProgressUnreadable: record = None`; `blocker =
  execute.refusal(record.steps, project_root) if record is not None else
  None`; when `blocker` is not None the finding is `Finding("error",
  PROGRESS, STALE_MIGRATION + report.blocker_line(blocker)[len("B17 "):])`
  (that is `<where>: <why>; <fix>`, as `tcw migrate` prints it after its
  code), else today's `UNFINISHED_MIGRATION` finding. Also catch `OSError`
  from `refusal` (a file it hashes vanishing mid-read) and fall back to
  today's finding.
- Confirm `tcw.migrate.execute` imports nothing that imports
  `tcw.validate` at module level (`python -c "import tcw.validate,
  tcw.migrate.execute"`; `execute.check_after` imports `tcw.cli` inside the
  function only).

Done when: AC 6, 7 and 8 pass, and the whole suite. Spec AC 6-8.

## Documentation Sync

Evaluated against `tcw work docs` (run the `documentation-sync` skill at the
end of implement to confirm):

- `docs/upgrading/migration-guide-3.X-to-4.0.0.md` — under
  [Guide-Topic-Change] in spirit (it is the user-facing document for this
  command). `:508-511`: replace "restore it as it was, or restore the
  project, delete the progress record, and run again" with the new advice in
  prose: copy the changed file outside the project first, keeping its path
  within the project, and keep every copy until the end (or make one copy of
  the whole folder before the first round); the message says what to put
  back (the file as it was before the run, or no file when the run created
  it, or the moved files); run again; re-apply the change by editing the
  migrated file, never by copying the old-format copy over it; a deleted file
  is deleted again at its migrated place; and that restoring the whole
  project or deleting the record loses every change since, so the last
  resort copies the whole folder first. Add the case of no commit or copy from before the run (the spec's
  second risk). `:495-503`: add that `tcw validate` says when the record no
  longer matches the project, with the message's start. Keep "Do not edit the
  files between a stopped run and its re-run" as the advice to avoid the
  case.
- `docs/guide/linking-and-validation.md` [Guide-Topic-Change] — fires. The
  table row at `:314`: add a row after it for the stale record, `an
  unfinished 'tcw migrate' whose progress record no longer matches the
  project: <file>: …; <advice>`, severity `error`.
- `docs/development/use-cases.md` [Project-Setup-Change] — fires. S-8's
  bullet at `:690-694`: add that a re-run finding a file changed since the
  run stopped writes nothing and advises keeping the change first (TCW-159).
- The capability record `cli/migrate-a-tcw-3-x-project-to-tcw-4` (declared
  in `capabilities.yaml`): after "A run that stops partway is finished by
  running it again", add the sentence from the spec's Capability changes.
- `docs/changelogs/upcoming/TCW-159-a-stale-migration-progress-record-leads-validate-and-migrate-to-advice-that-would-discard-later-work.md`
  [Any-Code-Change] — fires: `## Fixed` (B17's advice and validate's
  finding for a changed file; the unreadable record's advice).
- `docs/release-notes/upcoming/<same folder name>.md` [Public-API] — fires:
  one plain paragraph.
- `README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`,
  `docs/guide/jira.md`, `examples/<setup>/README.md`,
  `skills/<component>/SKILL.md`, `skills/configure/references/<document>.md`
  — do not fire: no command, key, or agent behavior changes. Check
  `skills/setup/SKILL.md`'s migration section for the old advice text
  (`grep -rn "restore it as it was\|delete the progress record" skills docs`)
  and bring any copy into line.

## Verification

- Step 1's failing run, recorded before Step 2.
- Mutations, recorded: make `_advice` return the **new** text for every
  write; AC 1 must fail (it is a read input, **before**). Make it return
  **before** for every write; AC 2 must fail. Make it decide by the
  reporting step's own `expect` instead of the first step's; AC 16 must
  fail. Send a move with both places gone to **last resort**; AC 15 must
  fail. Drop the path from KEEP (name only the file's last part); AC 13 must
  fail.
- The spec's QA scenarios 1 and 2 by hand on a real 3.x project copy (one of
  `tests/migrate/data/`'s), interrupted by a read-only folder, with output
  recorded in the implement round. If a read-only folder does not interrupt
  the run where the scenario needs it, say so and record what was done
  instead.
