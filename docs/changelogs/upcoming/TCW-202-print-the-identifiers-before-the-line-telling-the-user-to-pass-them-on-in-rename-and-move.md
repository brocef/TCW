## Fixed

- `tcw work rename|move`, `tcw taxonomy rename|move` and
  `tcw capabilities rename|move` now write their `<old> -> <new>` lines (or
  the `--json` object) to standard output before the closing line
  "references in other projects are not rewritten; ... pass on the
  identifiers above" on standard error, and flush standard output before
  writing it, so the closing line is last both in a terminal and when the two
  streams share a pipe or file. Before, it came before the identifiers it
  refers to. What each stream carries is unchanged; only the moment the
  closing line is written moved (`move_object`'s tidy step in `tcw/move.py`).
  The rename and move samples in `docs/guide/work.md` and
  `docs/guide/taxonomy-and-capabilities.md` are captured again to match.
