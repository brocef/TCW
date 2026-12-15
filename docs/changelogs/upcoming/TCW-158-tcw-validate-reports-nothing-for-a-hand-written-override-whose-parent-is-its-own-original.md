## Fixed

- `FsTreeStore._parent_findings` (`tcw/store/fs.py`), shared by the taxonomy
  and capabilities stores: a `parent` at the object's own id-path that is a
  member of `chain(id_path)` (the override's original, or any copy further
  up) is now reported as `parent names the object itself`, the same rule
  `_refuse_parent_loop` applies to `tcw capabilities set --parent`. Before,
  only a parent equal to the object's own full identifier was caught, so a
  hand-written override naming its original passed `tcw validate`. A chain
  that cannot be built (`_chain_or_empty`) skips the test.
- `FsTaxonomyStore.add`: at an inherited path, a `--parent` that is a member
  of the path's chain is refused with `UsageError("parent names the term
  itself")` (exit 2) before anything is written. `tcw taxonomy add`, with or
  without `--flat` (another project's term is never nested into), could
  write such an override.
