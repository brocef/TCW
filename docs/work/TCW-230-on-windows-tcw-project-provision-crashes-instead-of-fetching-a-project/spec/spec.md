# Spec — On Windows, `tcw project provision` crashes instead of fetching a project

## Capability changes

None. `cli/fetch-a-project-that-is-not-on-this-machine` describes what
provisioning does, and does not name a platform. On Windows it now does what
the record says.

## Reproduction

On Windows 11 (Python 3.12, `fix/TCW-224` at 4507ffd8):

1. Make a bare repository holding a project `core`, and a project `app` whose
   `.tcw/tcw-manifest.yaml` lists `core` at `../core` with that repository.
2. Run `tcw project provision` in `app`.

**What happens.** It prints `→ core: <repository> → <folder>`, then a Python
traceback ending in
`AttributeError: module 'os' has no attribute 'O_DIRECTORY'` at
`tcw/store/fs.py:4609`, and exits 1. Nothing is cloned, and the staging folder
is never made.

**What should happen.** `core` is cloned to `../core`, as on macOS and Linux.

The same crash makes 20 tests in `tests/test_fetch_project.py` and most of the
59 failing tests in `tests/test_project_provision.py` fail on Windows (the
second group's first message line, `no store to fetch: …`, is unrelated; the
traceback below it is this one).

## Problem

`fetch_project` (`tcw/store/fs.py:4568`) guarantees that the folder a clone
is moved into is the folder it checked (TCW-115 Design 7.9, 7.10). It does
this by holding the target's parent open by a directory descriptor:

- `tcw/store/fs.py:4609`: `os.open(parent, os.O_RDONLY | os.O_DIRECTORY)`;
- `tcw/store/fs.py:4613`: `held = os.fstat(parent_fd)`, its identity;
- `tcw/store/fs.py:4620`: the staging folder is made with
  `os.mkdir(name, dir_fd=parent_fd)`;
- `tcw/store/fs.py:4650`: the clone is moved in with
  `os.rename(..., src_dir_fd=parent_fd, dst_dir_fd=parent_fd)`.

Windows has no directory descriptors. `os.O_DIRECTORY` does not exist there,
and `os.open` cannot open a folder at all, so the first of these crashes. Its
`mkdir` and `rename` do not accept `dir_fd` either (`os.supports_dir_fd` is
empty on Windows).

A second difference sits behind the first. On POSIX, `rename` replaces an
empty folder at the destination. On Windows it fails if anything is there.
`fetch_project` accepts an empty target (`_empty_or_absent`,
`tcw/store/fs.py:4646`), so on Windows an empty target folder would make the
move fail.

Fixing the crash shows four more differences on Windows, each one in
the same fetch:

- **A refused fetch leaves its staging folder behind.** git marks the files
  under `.git/objects` read-only, and on Windows `shutil.rmtree` cannot
  remove a read-only file. The removal in `fetch_project`'s `finally`
  (`tcw/store/fs.py:4717` before this change) fails with "Access is denied",
  and the user is told to remove the folder by hand. The same is true of the
  declared store's checkout (`FilesystemStore._obtain`, `tcw/store/fs.py:4443`
  before this change), whose `ignore_errors=True` leaves it behind silently.
- **A junction at the target's name is taken for an empty folder.**
  `os.lstat` reports a junction as a folder and not a link, so
  `_empty_or_absent` (`tcw/store/fs.py`) and `_folder_state`
  (`tcw/provision.py:218`) follow it and find it empty, where POSIX refuses a
  symbolic link at that name (`tests/test_fetch_project.py:77`).
- **A path below a file looks absent.** On Windows, `os.lstat` of
  `notes.txt/core` raises `FileNotFoundError`, where POSIX raises
  `NotADirectoryError`, so `_folder_state` (`tcw/provision.py:225`) answers
  `absent` instead of `occupied`.
- **A handle opens a file as readily as a folder.** Nothing like
  `O_DIRECTORY`'s `ENOTDIR` stops a parent that is a file. Without a check,
  making the staging folder in it raises an uncaught `FileNotFoundError`.

The sweep for defects like this one covered all of `tcw/`, looking for
directory descriptors, `O_DIRECTORY`/`O_NOFOLLOW`, process groups, POSIX
user IDs, POSIX-only modules and signals. It found only these three lines,
plus the process-group kill that TCW-224 already handles
(`tcw/work/generate.py:112`). The other three renames in `tcw/`
(`tcw/migrate/execute.py:90`, `tcw/object_folders.py:762`,
`tcw/store/fs.py:4441`) expect their destination to be absent. On Windows
they fail where POSIX would replace an empty folder, which is a refusal, not
a wrong result.

## Goals

1. On Windows, `tcw project provision` fetches and refuses exactly what it
   fetches and refuses on macOS and Linux.
2. On Windows, the folder written is still the folder checked: while the
   clone is made, checked and moved, the target's parent cannot be renamed
   or removed, nor can any folder above it on the same volume, and no name
   in the parent's path is a link or a drive letter standing for another
   place.
3. On Windows, a refused fetch leaves nothing behind, as on POSIX.
4. Nothing changes on macOS and Linux: the same system calls, in the same
   order.

## Non-goals

- Changing what is fetched or refused, or any message.
- Other Windows test failures (TCW-231) and path separators in messages
  (TCW-229).

## Design

A Windows process can hold a folder open by a handle:
`CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, …,
OPEN_EXISTING, FILE_FLAG_BACKUP_SEMANTICS)`. I checked on Windows 11 NTFS
that while such a handle, opened without `FILE_SHARE_DELETE`, is open:

- renaming the held folder fails (error 32);
- renaming its parent, or the folder above that, fails (error 5);
- removing it fails (error 32);
- making and renaming folders inside it works;
- all of these are allowed again once the handle is closed.

So for the folders that are really above the held one on that volume, every
name keeps naming the folder it named. That covers neither a link in the
path (a junction, a symbolic link) nor a drive letter that stands for
another place (`subst`, a mapped drive). The callers resolve the path first
(`tcw/provision.py:138` and `:160`), but a check by the handle itself makes
the claim true without relying on them.

Six private helpers in `tcw/store/fs.py`, and one change in
`tcw/provision.py`:

1. **Hold the folder** (`_hold_folder`).
   - On POSIX: `os.open(parent, O_RDONLY | O_DIRECTORY)`, unchanged.
   - On Windows: the `CreateFileW` call above, wrapped by
     `msvcrt.open_osfhandle` as a C runtime descriptor. So the existing
     `os.fstat(parent_fd)`, `_same_file` and `os.close(parent_fd)` work
     unchanged.
   - Then two checks, each refusing by raising an `OSError` that becomes the
     existing `FetchRefused("cannot open …")`:
     - the descriptor's `fstat` must be a folder. If not, the error is
       `NotADirectoryError`, which reads as POSIX's "Not a directory";
     - `GetFinalPathNameByHandleW`, with its `\\?\` prefix removed, must equal
       the path given, compared with `os.path.normcase`. If not, the error
       says "it leads to <final path>".
2. **Make a folder in it** (`_mkdir_in`): on POSIX
   `os.mkdir(name, dir_fd=fd)`; on Windows `os.mkdir(parent / name)`.
3. **Move within it** (`_rename_in`).
   - On POSIX: `os.rename(src, dst, src_dir_fd=fd, dst_dir_fd=fd)`,
     unchanged.
   - On Windows, `rename` refuses any destination that exists, so:
     - first `os.rmdir` the destination; `rmdir` removes only an empty
       folder, and the operating system checks that it is empty;
     - then `os.rename(parent / src, parent / dst)`;
     - if the rename fails after the `rmdir`, an empty folder is made again
       in its place (best effort), and the error becomes the existing "could
       not move the clone" refusal.
4. **Remove a clone** (`_remove_clone`). `shutil.rmtree`, except that on
   Windows a file refused with `PermissionError` is made writable and
   removed again. It is used for `fetch_project`'s staging folder and for
   `FilesystemStore._obtain`'s staging checkout.
5. **A link** (`_is_link`). This covers a symbolic link, and on Windows also
   any reparse point whose tag has the name-surrogate bit (`0x20000000`),
   which a junction's has. A OneDrive placeholder's tag does not, so it is
   still a folder. `_empty_or_absent` and `_folder_state` treat a link as
   occupied.
6. **A path below a file**, in `_folder_state`. On Windows, when `lstat`
   says not found, the nearest existing entry above decides: a folder means
   `absent`, anything else `occupied`. Off Windows the answer stays
   `absent`, as before.

Each helper branches on `sys.platform == "win32"`, as TCW-224's process-tree
kill does (`_kill_group`, `tcw/work/generate.py`).

## Abstraction litmus test

No new operation, and no change to an operation. Fetching a project is
done by the filesystem layer that resolves projects. How it pins a folder is a
private detail of that layer, and the model, the backend interface and the
Jira backend never see it.

## Use cases

- **UC-3, a monorepo of several projects,** and **UC-4, many repositories
  with a planning workspace:** a Windows user can now provision the projects
  a manifest names. On macOS and Linux nothing changes.
- **S-12, Operating system:** the known gap about `tcw project provision` on
  Windows is removed, and a requirement takes its place.

The checklist:

1. **Where does it look for things?** Unchanged: the manifest and the search,
   as before.
2. **What does it write, and where?** The same staging folder and target as
   on POSIX.
3. **What if it fails part way?** The same `finally` block removes the staging
   folder and any parent folders it made, as on POSIX.
4. **Other harnesses:** a CLI change, so it is the same under Claude Code,
   Codex and Pi.

## Acceptance criteria

1. On Windows, every test in `tests/test_fetch_project.py` passes, except:
   - tests that skip with a stated reason;
   - failures the implement round lists, each with a cause outside
     `tcw/store/fs.py` and `tcw/provision.py`.
2. On Windows, a real `tcw project provision` against a local bare
   repository clones the project into place and exits 0, leaving no
   `.tcw-staging-*` folder. A refused one also leaves none. Both are checked
   by hand in the implement round.
3. Windows-only tests in `tests/test_fetch_project_platform.py` show the pin:
   - while the folder is held, it cannot be renamed or removed, and the
     folder above it cannot be renamed;
   - `fstat` matches `stat`;
   - all are allowed again after it is released.
4. Windows-only tests:
   - an empty target folder is replaced by the clone;
   - a non-empty one is not;
   - a failed move leaves the empty folder in place.
5. Windows-only tests:
   - a parent that is a file is refused with "Not a directory";
   - a junction at the target's name is refused as a link is, and
     `_folder_state` calls it `occupied`;
   - a parent reached through a junction is refused with "it leads to";
   - a path below a file is `occupied`.
6. A test that runs on every platform: a clone holding read-only files is
   removed.
7. On POSIX only, so in the macOS and Linux CI jobs, a test records the
   keyword arguments of `os.open`, `os.mkdir` and `os.rename` during a
   fetch. It shows `O_DIRECTORY`, `dir_fd=` and `src_dir_fd`/`dst_dir_fd`,
   all the held descriptor.
8. Every test in criteria 3–7 goes red when the line it guards is broken,
   one mutant each, recorded in the implement round.
9. `docs/development/use-cases.md` S-12 no longer lists provisioning as a
   gap, and names the pin as a requirement.
10. The full suite on Windows has no failure that is not in the list
    recorded at `4507ffd8` (`C:/Users/brian/Projects/tcw-wt/merge.fails` on
    the Windows machine, 669 tests). The implement round repeats the count.

### Coverage

| #   | Goal 1 | Goal 2 | Goal 3 | Goal 4 |
| --- | ------ | ------ | ------ | ------ |
| 1   | yes | n/a: results only | yes | n/a: Windows run |
| 2   | yes | n/a: hand check | yes | n/a: Windows |
| 3   | n/a: pin only | yes | n/a | n/a: Windows-only |
| 4   | yes | n/a: after every check | n/a | n/a: Windows-only |
| 5   | yes | yes (junction in the path) | n/a | n/a: Windows-only |
| 6   | n/a | n/a | yes | yes: runs on POSIX too |
| 7   | n/a | n/a | n/a | yes |
| 8   | n/a: guards 3–7 | n/a | n/a | n/a |
| 9   | n/a: docs | n/a | n/a | n/a |
| 10  | yes | yes | yes | n/a: macOS and Linux run in CI |

## Risks

- **A handle held by something else.** If another program has the parent
  open without `FILE_SHARE_WRITE`, the open fails with a sharing violation.
  That is a `FetchRefused` naming the folder, not a crash. Explorer and
  editors share read, write and delete, so this is rare.
- **Antivirus.** A scanner briefly holding a file under the staging folder
  can make the move fail with error 5. That is the existing "could not move
  the clone" refusal, and running the command again succeeds. Not new: the
  checkout path in `FilesystemStore` has always had it.
- **Network shares and letterless volumes.** On an SMB share, the server
  may not enforce the refusal to rename an ancestor. A volume mounted in a
  folder, with no drive letter, is not a folder above the held one. Neither
  has been tested, and neither is a setup in the use-cases document.
- **ReFS and Dev Drive.** There `st_ino` is 128 bits. If `os.stat` and
  `os.fstat` disagreed, `_same_file` would fail safe, with the "is not
  empty" message that check shares. This has not been tested.
- **Win32 name rules.** Windows drops trailing dots and spaces from a name,
  so `parent / name` can name a different entry than its text, though always
  one inside the same parent. This is unchanged by this item, and not a
  follow-up: the leading-dot refusal at `tcw/provision.py:164` already
  stops `..` names.

## Notes

The design was checked by a read-only advisor, and its points were adopted.
They are listed in the implement round's `## Autonomous decisions`.
