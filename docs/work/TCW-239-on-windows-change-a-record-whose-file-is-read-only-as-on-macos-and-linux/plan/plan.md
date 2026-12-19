# Plan — On Windows, change a record whose file is read-only, as on macOS and Linux

1. **Tests first**, in `tests/test_removal.py`: criteria 1 to 4 with stand-ins, as the tests of TCW-236 do; 5 for Windows only.
2. `replace_file`, with `retry_read_only` taking what to make writable apart from what to call.
3. `_atomic_write_all` uses it and `remove_file`.
4. The use-case document's S-12, the changelog and the release note.
