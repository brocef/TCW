## Fixed

- When a file was changed after `tcw migrate` stopped, the re-run's blocker
  B17 advised "restore it as it was, or restore the project from version
  control, delete the progress record, and run 'tcw migrate' again", and both
  choices threw the change away (TCW-159). Its advice now depends on what the
  progress record expects at that file (`tcw.migrate.execute.advice`): the
  file as it was before the run, no file (one the run created, decided by the
  first step that touches the path), the moved files (a move already made),
  or the text a write left (a file phase A wrote, which a re-run does not walk
  again, or a written file whose 3.x input the run has since deleted, such as
  `tcw-capability.yaml` after its `meta.yaml` is gone), with a one-line
  `python3` command that writes that text back exactly. Every text first
  copies the changed file outside the project keeping its path, says to stop
  where the content to put back exists nowhere, and says to re-apply the
  change by editing the migrated file; a move whose two places are both gone
  also names the new place, to delete again afterwards. A
  move with both places present and a deletion's waited-for file are the last
  resort, which copies the whole project folder before restoring it. What a
  re-run refuses and writes is unchanged.
- `tcw validate` reported every progress record as `an unfinished 'tcw
  migrate': run 'tcw migrate' again in this project to finish it`, which led
  to the advice above. When a re-run would be refused (`execute.refusal`), it
  now reports `an unfinished 'tcw migrate' whose progress record does not
  match the project:` followed by `tcw migrate`'s B17 line, word for word.
- A progress record `tcw migrate` cannot read advised restoring the project
  and deleting the record; it now says to copy the whole project folder,
  untracked files included, outside it first.
- A command run in a TCW 3.x project said it had "no .tcw/ folder", which was
  false after a `tcw migrate` run that stopped before writing
  `.tcw/tcw-config.yaml`: by then `.tcw/` holds the progress record. The
  refusal now says `no .tcw/tcw-config.yaml`, the file whose absence makes the
  project 3.x (`tcw.project_files.LEGACY_PROJECT`).
