# Plan — On macOS and Linux, make migrate's advice for putting a file back work for a path with a character outside the BMP, such as an emoji

1. **Test first:** `test_the_posix_program_writes_the_file_exactly_on_any_system`
   (`tests/migrate/test_stale_progress_advice.py`), parametrized over
   `WRITE_BACK_PATHS`. See it red for the 😀 path with `StopIteration`.
2. **Fix:** `_json_text` in `tcw/migrate/execute.py`, used by the POSIX branch
   of `_write_back`; drop `_write_back`'s own `import json`, no longer used.
3. **Mutation check:** with `_json_text` made to return `json.dumps(value)`,
   the 😀 case goes red again.
4. **Docs:** a changelog and a release-note entry.
5. **Full suite** on Windows, and main's CI on Linux once merged.
