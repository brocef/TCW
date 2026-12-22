## Added

- The capability status `Delegated` (TCW-188, GitHub #84). `tcw validate` gives a warning for each capability whose combined status is `Delegated` and set by another project (`_unset_findings` in `tcw/store/fs.py`). `Delegated` with `Gaps` or `Blocked by` is an error, and `tcw capabilities add` refuses it (`delegated_problems` in `tcw/store/base.py`).
