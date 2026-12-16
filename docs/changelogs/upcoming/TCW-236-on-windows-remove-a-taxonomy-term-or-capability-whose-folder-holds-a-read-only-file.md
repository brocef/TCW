## Fixed

- On Windows, a file or folder with the read-only attribute is deleted, as
  macOS and Linux delete it, by `tcw taxonomy rm`, `tcw capabilities rm` and
  `tcw capabilities reset` (`FsTreeStore._rm`, which reported the removal as
  partial), by `tcw migrate` (`_delete`, and `_remove_emptied` and
  `remove_emptied` for a folder a move or a deletion empties, which stopped
  every re-run in the same place), by `tcw project convert-records`, and by
  `tcw project new` when it replaces the pristine default work store (which
  stopped with `[WinError 5] Access is denied`). A project fetched onto an
  empty read-only folder (`_rename_in`, used by `fetch_project`) now takes
  its place, as POSIX `rename` replaces it, instead of being refused with
  "could not move the clone into …". Only an entry refused while
  it is read-only is made writable and deleted again; one refused for
  another reason, such as a file another program holds open, keeps its
  attribute and is reported as before (TCW-236).

## Internal

- `tcw/removal.py`: `retry_read_only`, `remove_file`, `remove_empty_folder`
  and `remove_tree(path, on_error=None)`. `_remove_clone` (TCW-230) now uses
  `remove_tree`. A link is never made writable, since `chmod` follows it on
  Windows. Only an `OSError` goes to `remove_tree`'s `on_error`, so a Ctrl-C
  stops even a removal that keeps going past errors (TCW-236).
