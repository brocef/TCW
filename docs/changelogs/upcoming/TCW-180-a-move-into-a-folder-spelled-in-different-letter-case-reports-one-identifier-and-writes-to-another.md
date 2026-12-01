## Fixed

- `tcw taxonomy move`, `tcw capabilities move` and `tcw work move` refuse,
  with exit 3, a part of `--into` that matches an existing entry only when
  letter case is ignored, naming the entry as it is spelled on disk:
  `'auth' in auth is spelled Auth here (docs/capabilities/Auth); letter case
  counts in an id-path, so give it as Auth`. When that entry is a file, the
  message says a file of that name is there instead of suggesting its
  spelling. The check is in `_moved_to` (`tcw/move.py`), after the
  reserved-name and fixed-folder checks, and decides from the folder's
  listing (`exact_child`), not the disk's own lookup, so a disk that ignores
  case and one that respects it give the same answer. Before, such a part
  was taken for a missing organising folder: on a disk that ignores case the
  object landed in the existing folder while the printed identifiers,
  rewritten references and Jira `TCW Item` values kept the typed spelling,
  and a later part skipped the "inside an object's folder" check; on a disk
  that respects case a second folder differing only in case was made.
