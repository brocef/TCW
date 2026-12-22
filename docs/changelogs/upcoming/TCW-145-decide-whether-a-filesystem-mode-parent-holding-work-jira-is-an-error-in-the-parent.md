## Changed

- `work.jira` in a project without `backend: jira` is no longer an error (TCW-145). Every other problem in the block still is, except a missing key, which a child may set (`problems_for_children` in `tcw/work/jira/config.py`).
