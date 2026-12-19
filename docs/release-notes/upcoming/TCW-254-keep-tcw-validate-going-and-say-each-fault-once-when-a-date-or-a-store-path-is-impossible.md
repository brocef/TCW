## Fixes

- A mistyped date in one file, such as `2026-13-45`, no longer ends `tcw validate` with one line that names no file. The error now names the file and the line, and the other findings are still shown. `tcw work list`, `tcw capabilities list` and `tcw taxonomy list` still stop at such a file, and now name it too.
- `tcw validate` no longer crashes when a store's `path` names a user that does not exist, and it reports a wrong `path` once.
- `tcw project new` no longer tells you to run `tcw project provision` when that command would refuse.
