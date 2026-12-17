# Spec — On Windows, remove a taxonomy term or capability whose folder holds a read-only file

## Capability changes

None. `remove-a-local-term`, `remove-a-capability` and `reset-an-override`
already say a removal deletes the object's files. This change makes Windows
do what they say. No record changes.

## Reproduction

Verified on Windows 11 with `main` at c6a42304:

```sh
git init -q && tcw project new --id q
echo "A term." | tcw taxonomy add alpha --kind vocabulary
mkdir docs/taxonomy/alpha/resources && echo x > docs/taxonomy/alpha/resources/locked.txt
attrib +R docs\taxonomy\alpha\resources\locked.txt      # (cmd) mark it read-only
tcw taxonomy rm q.taxonomy/alpha
```

It printed `removed` for `description.md` and `tcw-taxonomy.yaml`, then
`tcw taxonomy rm: the removal was partial: 2 of 3 files removed; still
present: docs/taxonomy/alpha/resources/locked.txt (Access is denied)`, and
exited 1. `docs/taxonomy/alpha/resources/locked.txt` was left behind.

On macOS and Linux the same steps (with `chmod a-w`) remove the term
completely: deleting a file needs write access to its folder, not to the
file.

## Problem

- `FsTreeStore._rm` (`tcw/store/fs.py:1656`) deletes the folder with
  `shutil.rmtree` and collects every error (`fs.py:1671-1674`). On Windows a
  file with the read-only attribute cannot be deleted (`PermissionError`,
  `WinError 5`), so the removal is reported as partial (`fs.py:1675-1688`).
  `_rm` is reached from `tcw taxonomy rm` (`fs.py:2788`),
  `tcw capabilities rm` (`fs.py:3395`) and `tcw capabilities reset`
  (`fs.py:3497`), each through `_rm_object` (`fs.py:1691`).
- The repository-wide sweep for the same defect (a delete that POSIX
  completes and Windows refuses because of the read-only attribute) finds
  four more deletes of files and folders TCW owns:
  1. `convert_records.py:320`: `os.remove(step.path)`, a record file that
     `tcw project convert-records` replaces;
  2. `migrate/execute.py:98-99`: `_delete`, a TCW 3.x file that
     `tcw migrate` removes (`execute.py:356`, `:461`);
  3. `store/fs.py:688`: `shutil.rmtree(default_root)`, the untouched
     default store (`.gitkeep` and empty files only, `fs.py:605-624`) that
     `tcw project new --work-path` and the like replace when they move a
     store elsewhere. With no error handler, one refused file stops the
     command with a traceback;
  4. `object_folders.py:786-797` `remove_emptied`: `os.rmdir` of each
     folder a removal or move left empty. On Windows a folder with the
     read-only attribute is not removed (probe: `os.rmdir` of a read-only
     empty folder raised `PermissionError`), and the folder stays, which
     `tcw validate` then reports.
- `_remove_clone` (`fs.py:4507-4531`, TCW-230) already does the right thing
  for git's read-only object files: on Windows it makes each refused file
  writable and removes it again. Nothing else shares that code.

## Goals

1. On Windows, every delete listed above removes a file or folder whose only
   obstacle is the read-only attribute, as macOS and Linux do.
2. One helper does this, used by every site above and by `_remove_clone`.
3. A delete that still fails for another reason (the file is open in
   another program, the user lacks permission) fails as it does today, and
   the file's read-only attribute is left as it was found.

## Non-goals

- **Writing over a read-only record.** On Windows `os.replace` onto a
  read-only file fails too (probe: `PermissionError`, `WinError 5`), so
  `tcw taxonomy set` on a read-only `description.md` fails where POSIX
  succeeds. That is a write, not a removal; it is recorded in S-12 and filed
  as its own item rather than widening this one.
- Cleanup after a failed write (`fs.py:1646`, `fs_backend.py:388`,
  `fs_backend.py:474`): these remove files the same command has just written,
  which are never read-only.
- Folders TCW made in the same command (`object_folders.py:779`,
  `fs.py:4811`): never read-only.
- No change on macOS and Linux.

## Design

New module `tcw/removal.py`, private to TCW:

1. `retry_read_only(remove, name, error)`: re-raises `error` unless all of
   these hold: the system is Windows; `error` is a `PermissionError`;
   `remove` is `os.unlink`, `os.remove` or `os.rmdir`; `name` is not a link;
   and `name` lacks the write bit (`os.lstat(name).st_mode & stat.S_IWRITE`
   is 0, which on Windows is the read-only attribute). Then it clears the
   attribute (`os.chmod(name, stat.S_IWRITE)`) and calls `remove(name)`
   again. If that fails, it restores the original mode and raises the new
   error.
2. `remove_file(path)`: `os.unlink`, through `retry_read_only` on
   `PermissionError`.
3. `remove_empty_folder(path)`: `os.rmdir`, the same way.
4. `remove_tree(path, on_error=None)`: `shutil.rmtree` whose error handler
   calls `retry_read_only`; an error it re-raises goes to `on_error(exc)`
   when given, and is raised otherwise. `onexc` on Python 3.12 and later,
   `onerror` before, as `_rm` does now.

The sites use them:

| Site | Today | After |
| --- | --- | --- |
| `_rm` (`fs.py:1671`) | `rmtree(onexc=errors.append)` | `remove_tree(path, on_error=errors.append)` |
| `convert_records.py:320` | `os.remove` | `remove_file` |
| `migrate/execute.py:99` | `path.unlink()` | `remove_file(path)` |
| `fs.py:688` | `shutil.rmtree` | `remove_tree` |
| `remove_emptied` (`object_folders.py:786`) | `os.rmdir` | `remove_empty_folder` |
| `_remove_clone` (`fs.py:4519`) | its own `again` | `retry_read_only`, keeping `keep_going` |

`_remove_clone`'s `again` makes any refused file writable, read-only or
not. `retry_read_only` changes only a file that is read-only, so a file
refused for another reason is left as it was. For git's object files, which
are read-only, the result is the same.

## Abstraction litmus test

No new operation. Removing a term or capability already belongs to the
taxonomy and capabilities stores (`TaxonomyStore`, `CapabilitiesStore`).
How the filesystem store deletes a file is a private detail of the
filesystem adapter, and a non-filesystem store has no read-only attribute.

## Use cases

- **S-12 Operating system:** the known gap "On Windows a read-only file
  cannot be deleted, …" is removed, and a requirement added: a delete that
  macOS and Linux complete is completed on Windows when the file's
  read-only attribute is all that stops it. The write case is added as a new
  known gap, naming its item.
- **UC-1 to UC-8:** unaffected. Where the store lives does not change what a
  delete does.

The checklist:

1. Where it looks: unchanged; the same paths are deleted.
2. Whose things: only the files each command already deletes.
3. Across projects: no.
4. Backends: the filesystem store only; Jira keeps no taxonomy or
   capability records.
5. Who: no assumption about a person.
6. Harness: none.
7. Halfway: unchanged. A delete that still fails is reported as it is
   today, naming what is left.
8. A single project: nothing on macOS and Linux; on Windows, one `lstat`
   only when a delete has already been refused.
9. Older or newer TCW: no file format changes.
10. Tests: Windows-only tests, with a real read-only attribute.

## Acceptance criteria

1. On Windows, `tcw taxonomy rm` of a term whose `resources/` holds a
   read-only file exits 0, prints a `removed` line for that file, and leaves
   no folder. The message `the removal was partial` is absent.
2. The same holds for `tcw capabilities rm` and for `tcw capabilities reset`
   of an override.
3. On Windows, `tcw project convert-records` and `tcw migrate` delete a read-only
   file they replace, and `remove_emptied` removes an empty read-only
   folder.
4. On Windows, `tcw project new` with a store path elsewhere replaces an
   untouched default store whose `.gitkeep` is read-only, without a
   traceback.
5. A file refused for another reason (on Windows, one held open without
   delete sharing) is still reported as partial, and its read-only attribute
   is unchanged afterwards.
6. `_remove_clone` still removes a clone with read-only object files
   (the existing TCW-230 tests pass).
7. macOS and Linux behave as before (the full suite passes there).

### Coverage

| # | `_rm` | convert | migrate | default store | `remove_emptied` | `_remove_clone` |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `test_rm_removes_a_read_only_file` (taxonomy) | n/a: no delete there (`convert_records.py:320` only) | n/a (`execute.py:99` only) | n/a (`fs.py:688` only) | covered: the emptied folder above | n/a |
| 2 | the same test, parametrized over capabilities `rm` and `reset` | n/a | n/a | n/a | n/a | n/a |
| 3 | n/a | `test_convert_removes_a_read_only_record` | `test_migrate_deletes_a_read_only_file` | n/a | `test_an_emptied_read_only_folder_is_removed` | n/a |
| 4 | n/a | n/a | n/a | `test_relocating_replaces_a_read_only_default_store` | n/a | n/a |
| 5 | `test_a_file_held_open_keeps_its_read_only_attribute` | through the same helper | through the same helper | through the same helper | n/a: a folder is not held | n/a |
| 6 | n/a | n/a | n/a | n/a | n/a | `tests/test_fetch_project*.py` (TCW-230) |

## Risks

- **Deleting a file someone marked read-only on purpose.** Every site is an
  explicit removal that macOS and Linux already carry out. TCW never deletes
  a file it would not delete there.
- **Restoring the mode after a second failure** could itself fail. Then the
  second failure is still raised, and the file is left writable. Noted, not
  handled.

## Notes

Found by the Windows sweep's triage (TCW-234), recorded in S-12 as "No item
yet".
