# Implement round 2

The work was done by hand on `fix/windows-sweep`. It answers review round 1's
findings 2–6; review round 1 itself recorded the two mutants finding 1
asked for.

## What was done

1. **Finding 3: the store checkout's cleanup.** `_remove_clone` takes
   `keep_going`.
   - With it, on POSIX it is `shutil.rmtree(path, ignore_errors=True)`, the
     call `_obtain` made before TCW-230.
   - On Windows it makes each read-only file writable and removes it again,
     and leaves what still cannot be removed.
   - `_obtain` calls it with `keep_going=True` in place of
     `suppress(OSError)`, which had stopped at the first failure.
2. **Finding 6: the UNC prefix.** The prefix stripping moved into
   `_plain_path`, which a test checks on every system for a share, a drive,
   and a path without the prefix.
3. **Finding 2: `..` through a missing folder.** It is recorded as a known
   gap in S-12, not changed. `_bound_problem` is not this item's code, and
   the path leads to the same folder on both systems, so nothing is fetched
   where it should not be.
4. **Finding 5: wording.**
   - The release note no longer claims a refused fetch left a
     `.tcw-staging-…` folder; a released Windows version crashed before
     making one. It names the leftover users did see, a store checkout's
     `.<name>.tcw-…`.
   - The changelog says "on the same volume".
5. **Finding 4: a wrong count.** Round 1 said 39 tests still fail in
   `tests/test_project_provision.py`. The right count is 27. Round 1 is
   left as written.

## Tests

- `test_the_final_path_loses_only_its_long_path_prefix` runs everywhere.
  With the UNC branch removed, it goes red.
- `test_a_cleanup_after_a_failure_removes_what_it_can` runs on Windows: a
  file held open is left, and a read-only file beside it is removed.
  - With the handler raising again, it goes red.
  - It also checks that without `keep_going` the error still propagates.
- `test_posix_cleanup_after_a_failure_is_rmtree_ignoring_errors` runs off
  Windows, and records the call.
- `tests/test_fetch_project_platform.py`, `test_fetch_project.py`,
  `test_store_provisioning.py` and `test_project_provision.py` on Windows:
  28 fail. All 28 also fail in TCW-229's full run (`sweep229e`), so none is
  new.
