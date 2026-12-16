# Implement round 1

Worked by hand on branch `fix/windows-sweep`, starting from `4507ffd8`,
because TCW's own code is being changed (CLAUDE.md). The ticket was moved to
In Progress after the first code was written, not before as this project
asks. The code was written while the advisor was reading the spec, and then
revised to its answer.

## What was done

1. **The pin** (plan step 1). In `tcw/store/fs.py`:
   - `_hold_folder` holds a folder: on POSIX with an `O_DIRECTORY` open, as
     before; on Windows with a `CreateFileW` handle opened without
     `FILE_SHARE_DELETE`, wrapped by `msvcrt.open_osfhandle`.
   - `_mkdir_in` and `_rename_in` work through the descriptor on POSIX and
     by path on Windows.
2. **The other Windows differences** (plan step 2):
   - `_hold_folder` refuses a parent that is a file (`NotADirectoryError`),
     and one whose final path, from `GetFinalPathNameByHandleW`, is not the
     path given ("it leads to …").
   - `_rename_in` on Windows `rmdir`s an empty destination first, and makes
     it again if the move fails.
   - `_remove_clone` clears the read-only bit git puts on `.git/objects`
     files and removes again. It is used in `fetch_project`'s `finally` and
     in `FilesystemStore._obtain`.
   - `_is_link` counts a reparse point with the name-surrogate bit (a
     junction) as a link, in `_empty_or_absent` and in
     `tcw/provision.py`'s `_folder_state`.
   - `_folder_state`, on Windows only, answers `occupied` for a path below a
     file.
3. **`fetch_project` uses them** (plan step 3). Its three calls now go
   through `_hold_folder`, `_mkdir_in` and `_rename_in`.
4. **Hand check** (plan step 4, AC2). It ran on Windows 11 with this
   branch's `tcw`, in a scratch folder: a bare `core.git` holding project
   `core`, and `app` whose manifest names `core` at `../core`.
   - No `core` folder: `→ core: … → …\core`, then `core: fetched into …`.
     Exit 0, `core/.tcw/tcw-config.yaml` present, no staging folder.
   - An empty `core/`: fetched into it, exit 0.
   - A `core/` holding `f`: `core: …\core is not empty; move it aside, …`,
     exit 1, and `f` is unchanged.
   - The repository changed to hold project `other`:
     `… holds project 'other' at '.', not 'core'`, exit 1, no `core/`, and
     no `.tcw-staging-*` left.
5. **Documentation Sync** (plan step 5):
   - `docs/changelogs/upcoming/TCW-230-….md`, under `## Fixed`;
   - `docs/release-notes/upcoming/TCW-230-….md`;
   - `docs/development/use-cases.md` S-12: the provisioning gap is removed,
     and the pin is a requirement.

   I checked the other entries and none fire. No command, key, on-disk
   layout or workflow changes, so README, CONTRIBUTING, the guides, the
   skills, the configure references, `documentation.md` and the examples are
   untouched.

## Tests

- **`tests/test_fetch_project_platform.py`** (new): 10 tests run on Windows
  and pass; the POSIX recording test (AC7) is skipped here and runs in CI.
- **`tests/test_fetch_project.py`:** `42 passed, 1 skipped`. The skip is
  `test_bound_the_strict_resolution`, with its reason stated: Windows
  collapses `..` by text before it looks at the disk, so
  `../nowhere/../base` is `../base` there and no link can move it (AC1).
- **Mutants (AC8).** Each was applied to one line and turned exactly its own
  test red:

  | Line broken | Test that went red |
  | --- | --- |
  | `_hold_folder`'s folder check | `test_a_parent_that_is_a_file_is_refused_as_not_a_folder` |
  | `_is_link`'s name-surrogate bit | `test_a_junction_at_the_target_is_refused_as_a_link_is` |
  | the final-path comparison | `test_a_parent_reached_through_a_junction_is_not_held` |
  | `_folder_state`'s walk | `test_a_folder_below_a_file_is_occupied_as_on_posix` |
  | the `mkdir` after a failed move | `test_a_failed_move_puts_the_empty_folder_back` |
  | `_remove_clone`'s `chmod` | `test_a_clone_with_read_only_files_is_removed` |
  | `_rename_in`'s `rmdir` | `test_a_rename_in_a_held_folder_replaces_only_an_empty_folder` and `test_a_fetch_into_an_empty_folder_replaces_it` |

- **Full suite on Windows (AC10),** `pytest -n 10`, run just now:
  `611 failed, 9292 passed, 176 skipped`. Every failure is in the 669 from
  `4507ffd8` (`comm -13 merge.fails sweep230.fails` is empty), so this item
  fixed 58. Most of the 611 are TCW-229's backslash paths and TCW-231's test
  portability.
  - The 39 left in `tests/test_project_provision.py` are not this item's. They
    come from the stand-in git, which Windows never runs because a file
    without `.exe` is not found by `CreateProcess`, from `chmod(0)`, and from
    backslash paths, so they belong to TCW-231 and TCW-229.
  - That run came before the skip above; with it, `tests/test_fetch_project.py`
    has no failure.
- **Also run:** `tests/test_static_guards.py`, `tests/test_subprocess_stdin.py`
  and `tests/test_documentation_layout.py` pass, and `tcw validate` gives
  `0 errors, 0 warnings, 0 unresolved`.

## What the plan or spec got wrong

- **The spec saw only the crash.** Behind it were four more Windows
  differences in the same fetch:
  - read-only git files left the staging clone behind;
  - a junction counted as an empty folder;
  - a path below a file looked absent;
  - a handle opened a file as readily as a folder.

  The advisor found the last three. The spec and plan were revised before
  this round.
- **The plan named `tests/test_fetch_project_windows.py`.** The file is
  `tests/test_fetch_project_platform.py`, because one of its tests runs on
  every platform and one only on POSIX.
- **The spec's first design deleted an empty target and did not put it back
  when the move failed.** The advisor proposed either making it again or
  moving it aside into the staging folder. I chose making it again. `rmdir`
  removes only an empty folder, and the system enforces that. A folder moved
  aside into the staging folder could fill up meanwhile, and would then be
  deleted with that folder.

## Records

None changed. `capabilities.yaml` declares nothing, and no capability record
names a platform.

## Autonomous decisions

- **Is a held handle a sound stand-in for a directory descriptor?** One
  advisor was available, a read-only Opus subagent; Codex is not installed
  on this machine. It agreed, with changes:
  - a final-path check, so that the pin does not rely on callers resolving
    the path;
  - refusing a parent that is a file;
  - treating junctions as links;
  - not losing the user's empty folder on a failed move;
  - recording the read-only clone fix in the spec.

  I adopted all of them. I rejected its alternative, `NtCreateFile` relative
  to a root handle. That is about 100 lines of `ntdll` bindings, and it would
  make only two calls relative, since git, the checks and the removal all
  work by path on POSIX too.
- **Moving the item out of request.** Brian's instruction for this run,
  "autonomously fix any and all remaining Windows-specific bugs", is what I
  acted on. This is recorded on the ticket.
