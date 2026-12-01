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
- `move_object` refuses a work item named by a path it is no longer at
  (`tcw work move <old path> --top` or `--into …` after the item was moved)
  as not found (exit 4) right after the lookup, before any rule that assumes
  the object is there. Before, `--top` said "is already at the top of the
  store" (TCW-144's words; earlier, "already has that name") and `--into`
  said "already exists", both exit 3. Found at this item's review.
- Adversarial review fixes: a destination part that is a file of exactly
  that name is refused (exit 3) before anything is written; it used to
  rewrite references, fail at the folder move with "File exists", and advise
  running the same command again. The not-found check reads the folder
  listings (`exact_path`), so an item named with its folder in other letter
  case gets exit 4 and the folder's spelling on every disk, instead of
  "run the same command again" on a disk that ignores case.
