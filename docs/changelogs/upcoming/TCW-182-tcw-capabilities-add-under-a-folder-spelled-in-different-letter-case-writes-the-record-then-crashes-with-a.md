## Fixed

- `tcw capabilities add` and `tcw taxonomy add` (and so `POST /api/capabilities`
  and `POST /api/taxonomy` in `tcw serve`) refuse, with `Refused` (exit 3, HTTP
  409), a path one of whose folders exists spelled in other letter case, a file
  where a folder of the path would go, and a last part differing only in case
  from an entry already there. The check walks the whole path to be written,
  after `--parent` places it, reading each folder's listing with `exact_child`,
  so both kinds of disk give the same answer. Before, on a disk that ignores
  case, `add auth/login` beside `Auth` wrote the record into `Auth/login` and
  then crashed in `_warn_folder` with `AttributeError` (TCW-182); on one that
  respects case it made a second folder `auth` beside `Auth`; and a file at a
  middle part failed with `[Errno 20] Not a directory` (exit 1).

## Internal

- `tcw.object_folders.spelled_part`, the per-part spelling check of a move's
  destination, moved out of `tcw.move._moved_to` unchanged so that `add` and
  `move` share its three messages; `tcw.store.fs._refuse_other_spelling` walks
  a new object's path with it.
