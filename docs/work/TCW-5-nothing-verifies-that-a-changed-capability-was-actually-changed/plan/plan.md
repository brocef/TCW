# Plan — Nothing verifies that a changed: capability was actually changed

1. **Tests first**, in `tests/work/test_advance.py` (when the starts are recorded, and what the gate then refuses) and `tests/work/test_gates.py` (the file's form, and the real stores' tokens). `FakeReader` gets `revision`.
2. `own_revision` in `tcw/store/base.py` and `tcw/store/fs.py`, for both axes, without the `tcw-version` line.
3. `capabilities-start.yaml` in `tcw/work/layout.py`, and among an item's fixed files in `tcw/object_folders.py`.
4. `record_starts`, `read_starts`, `not_compared` and the gate's comparison in `tcw/work/gates.py`; `RecordsReader.revision`.
5. `tcw/work/advance.py`: record on the first forward move into implementation, before the `post` hooks, and name what was not compared.
6. `tcw/rewrite.py`: a rename does not list the starts file as a mention.
7. Break each behavior in a scratch copy, and see the test named for it fail.
8. **Documentation**, as one block: the records `work/advance-a-work-item` and `cli/validate-a-project`; the guides `work.md` and `taxonomy-and-capabilities.md`; the `capabilities` skill; the changelog and the release note.
9. The whole suite, `tcw validate`, and the QA plan by hand.
