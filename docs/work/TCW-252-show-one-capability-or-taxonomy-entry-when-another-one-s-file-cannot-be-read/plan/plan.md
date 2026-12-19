# Plan — Show one capability or taxonomy entry when another one's file cannot be read

One agent, on the branch `fix/broken-neighbour`.

## Steps

1. **Tests.** Create `tests/test_broken_neighbour.py`, on the fixtures of `tests/test_tree_inheritance.py`: `show` of a capability beside a broken one, in its three forms (criterion 1) and with an unchanged date; `show --scope up` of one inherited from a project that has a broken one (criterion 2); `set` (criterion 3); a term beside a broken term (criterion 5); `list` still stops and names the file (criterion 6). Add a test to `tests/serve/test_overrides.py` for the web app's address of one capability (criterion 4). Done when the tests of criteria 1 to 4 fail with the neighbour's YAML error and those of 5 and 6 pass.
2. **The fix.** In `tcw/store/fs.py`, `FsCapabilitiesStore._record` asks `_declaration_at(path)` in place of `_declarations().get(path)`. Done when every test of step 1 passes.
3. **The whole suite**, as CI runs it, with bare `pytest`.

## Documentation Sync

- `docs/changelogs/upcoming/TCW-252-show-one-capability-or-taxonomy-entry-when-another-one-s-file-cannot-be-read.md`: the cause and the fix (any code change).
- `docs/release-notes/upcoming/TCW-252-show-one-capability-or-taxonomy-entry-when-another-one-s-file-cannot-be-read.md`: what a user sees (the command line changes).
- `docs/guide/web-viewer.md`: an entry opens from its address beside a list that cannot be read (added when the page was tried by hand).
- No other entry fires. The guides do not say what `show` does beside a broken file, and no example, skill, configuration key or project setup changes.

## Verification

By hand, in a project with two capabilities: the first three scenarios of the QA plan with the checkout's own `tcw`, and the fourth with `tcw serve`.
