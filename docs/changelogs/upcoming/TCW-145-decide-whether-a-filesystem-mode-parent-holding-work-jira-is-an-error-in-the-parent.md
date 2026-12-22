## Changed

- `work.jira` in a project without `backend: jira` is no longer an error (TCW-145). Unknown keys under it, and values that are not mappings, still are (`name_problems` in `tcw/work/jira/config.py`).
