## Fixed

- A rename or a move refuses while a store is in a clone, or in a connected project's checkout, that this user may not read, and `tcw validate` says so instead of "is not a clone" or "has not been provisioned" (TCW-258, `_closed_checkout` and `closed_stores` in `tcw/store/fs.py`, `placed_checkouts` in `tcw/store/project.py`). `tcw validate` says once why a linked `docs/taxonomy` cannot be read, and names a folder whose files cannot be opened once, not each file.
