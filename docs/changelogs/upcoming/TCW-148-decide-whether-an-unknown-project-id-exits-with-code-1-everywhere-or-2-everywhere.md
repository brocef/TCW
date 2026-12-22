## Changed

- `cover` in `tcw/scope.py` raises `UnknownProject` (exit 1) for a `--project` no project has, in place of `UsageError` (exit 2) (TCW-148). A project that exists outside the scope still gives 2. `tcw serve` still answers 400.
