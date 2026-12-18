## Fixes

- A mistyped date in one file, such as `2026-13-45`, no longer stops `tcw validate` and `tcw work list`. The error now names the file and the line, and the rest is still shown.
- `tcw validate` no longer crashes when a store's `path` names a user that does not exist, and it reports a wrong `path` once.
- `tcw project new` no longer tells you to run `tcw project provision` when that command would refuse.
