## Fixed

- A command or web save that would write to, or delete from, a store that is
  the same folder as another store of the family, lies inside one, or holds
  one is refused before it changes anything: exit 3 on the command line, `409`
  `refused` on the web. Before, a child whose `capabilities.path` was its
  parent's folder could add records to the parent's store and delete the
  parent's records, with exit 0. The refusal puts the active project's store
  first, says `nothing was changed`, and names the `<store>.path` setting and
  the `.tcw/tcw-config.yaml` that causes the overlap (both configurations when
  that is not settled by one, the one project's two keys when both stores are
  its own). Reads and `--dry-run` are not checked.

## Internal

- The shared-folder rule moves from `tcw/validate.py`'s `_store_overlaps` to
  `tcw.ownership.shared_stores`, returning `SharedStore` pairs;
  `tcw validate`'s findings are unchanged. `tcw.ownership.refuse_shared_store`
  is the write check.
- Every leaf command declares `stores_written` in its parser defaults (`()`
  for none); `_dispatch` calls the check after `tcw -C` and before the
  command, and `tests/test_shared_store_writes.py` fails a leaf without a
  declaration, or a writing leaf declaring `()` outside an explicit list.
- `Route` gains `stores`; the web router checks them on every write request.
- A second check, `tcw.ownership.require_clear`, runs in the stores' write
  methods (`FsTreeStore._write_files` and `_rm`, `find_tree_writable`,
  `FsWorkBackend`'s and `JiraBackend`'s item writes) and in renames and
  `project convert-records`, which write around those methods. Stores cleared
  by the first check are remembered per command or request (`clearance()`),
  so a correctly declared command scans the family once. `exempt="migrate"`
  is the only exemption, and only `tcw/migrate/` may pass it.
- `FsWorkBackend` takes `project_root`, passed by `open_backend` and
  `item_folders`.
