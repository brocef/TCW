# Plan — On Windows, `tcw project provision` crashes instead of fetching a project

## Steps

1. **The Windows pin, tested first.** In `tcw/store/fs.py`, beside
   `_same_file`, add three private helpers:
   - `_hold_folder(path) -> int`;
   - `_mkdir_in(parent, fd, name)`;
   - `_rename_in(parent, fd, src, dst)`.

   They follow the spec's Design 1–3. On POSIX each makes exactly today's
   call. On Windows:
   - `_hold_folder` calls `CreateFileW` through `ctypes`, with
     `use_last_error=True`; a failure raises
     `OSError(0, strerror, path, winerror)` built from `ctypes.WinError`.
     It wraps the handle with `msvcrt.open_osfhandle(handle, os.O_RDONLY)`.
   - `_rename_in` removes an empty destination folder before renaming.

   New tests in `tests/test_fetch_project_platform.py`, Windows-only (spec
   AC3):
   - while held, `os.rename` of the folder and of its parent each raise
     `OSError`, and both succeed after `os.close`;
   - the identity from `os.fstat(fd)` equals `os.stat(path)`;
   - `_rename_in` replaces an empty destination and refuses a non-empty one.

   **Done when** those tests pass on Windows.
2. **The other Windows differences** (spec Design 1's two checks, and
   Design 4–6). Add `_is_link` and `_remove_clone` to `tcw/store/fs.py`, and
   give `_hold_folder` its folder check and final-path check. Use
   `_is_link` in `_empty_or_absent` and in `tcw/provision.py`'s
   `_folder_state`, and add `_folder_state`'s Windows-only walk up from a
   path below a file. Use `_remove_clone` at `fetch_project`'s `finally` and
   at `FilesystemStore._obtain`'s staging removal.

   The tests are spec AC4–6, in the same file. **Done when** they pass, and
   each goes red on its own mutant (AC8). The mutants are listed in the
   implement round.
3. **Use them in `fetch_project`.** Replace the three calls at
   `tcw/store/fs.py:4609`, `:4620` and `:4650`.

   A new POSIX test (spec AC7), in `tests/test_fetch_project_platform.py`, records
   calls to `os.open`, `os.mkdir` and `os.rename` through `monkeypatch`,
   wrapping the real functions. It asserts:
   - the open's flags include `O_DIRECTORY`;
   - the mkdir has `dir_fd=` the held descriptor;
   - the rename has `src_dir_fd` and `dst_dir_fd` equal to it.

   A new Windows test (spec AC4): a fetch into an empty existing target
   succeeds.

   **Done when**:
   - `tests/test_fetch_project.py` and `tests/test_project_provision.py`
     show no `O_DIRECTORY` or `dir_fd` failure on Windows (AC1);
   - what still fails in them is listed in the implement round with its
     cause.
4. **Hand check (AC2).** In the scratchpad on Windows, make a bare
   repository holding project `core`, and an `app` whose manifest names
   `core` at `../core`. Then:
   - run `tcw project provision`;
   - run it again with an empty `core/` folder already there;
   - run it again with a non-empty one.

   Record each exit status and the folder's contents in the implement round.
5. **Documentation Sync**, as one block:
   - `docs/changelogs/upcoming/<folder>.md` [Any-Code-Change], under `## Fixed`.
   - `docs/release-notes/upcoming/<folder>.md` [Public-API]: Windows users can
     now provision projects.
   - `docs/development/use-cases.md` [Project-Setup-Change], S-12: remove the
     provisioning gap and add the pin as a requirement (AC9).
   - Checked and not firing:
     - README, CONTRIBUTING, the guides, the skills and the configure
       references: no command, key, layout or workflow changes;
     - `docs/development/documentation.md`: no new Markdown location;
     - examples: none provisions.
6. **Full suite on Windows (AC10).** Compare it with
   `C:/Users/brian/Projects/tcw-wt/merge.fails` (the run at 4507ffd8): no
   test may fail that is not in it.

## Verification beyond the tests

- **macOS and Linux:** CI runs the suite there. Step 2's recording test is
  the evidence that nothing changed.
- **Network shares:** not verified (spec Risks).
