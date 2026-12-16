## Fixed

- `fetch_project` (`tcw/store/fs.py`) works on Windows, where it crashed
  with `AttributeError: module 'os' has no attribute 'O_DIRECTORY'`, so
  `tcw project provision` can fetch a project there.
  - Windows has no directory descriptors. `_hold_folder` holds the target's
    parent by a `CreateFileW` handle opened without `FILE_SHARE_DELETE`,
    wrapped by `msvcrt.open_osfhandle`. While it is open, Windows refuses to
    rename or remove the folder, or to rename any folder above it on the
    same volume, so its
    path keeps naming it, and `_mkdir_in` and `_rename_in` work by path.
  - The handle is refused unless `GetFinalPathNameByHandleW` gives back the
    same path, so no junction or drive letter in it leads elsewhere, and
    unless it is a folder.
  - On POSIX the three calls are unchanged: the `O_DIRECTORY` open, and
    `mkdir` and `rename` with `dir_fd`.
- On Windows, a fetch moved into an empty target folder replaces it, as
  `rename` does on POSIX. The folder is removed with `rmdir` and made again
  if the move then fails.
- On Windows, a refused fetch, and a declared store's checkout that fails,
  no longer leave their staging clone behind. git marks `.git/objects` files
  read-only, which `shutil.rmtree` cannot remove there; `_remove_clone`
  makes each one writable and removes it again. A store checkout's cleanup
  after a failure (`keep_going`) still removes what it can and leaves the
  rest, as `rmtree(ignore_errors=True)` did, and on POSIX is that call.
- On Windows, a junction at a fetch's target is refused as a symbolic link
  is (`_is_link`: a reparse point with the name-surrogate bit). A target
  below a file is `occupied`, not `absent` (`_folder_state` in
  `tcw/provision.py`), as on POSIX.
