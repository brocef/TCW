# Implement round 1 — Keep tcw validate going, and say each fault once, when a date or a store path is impossible

## What was done

1. `tcw/store/yaml_source.py`: a value that cannot be built is a `ConstructorError` with its line, and `safe_load` is used everywhere outside `tcw/migrate`.
2. `tcw/store/fs.py`: a store path with an unknown user is a `StoreDeclarationError`, and `tcw project new` passes such an error on in its own words.
3. `tcw/validate.py` and `FsCapabilitiesStore.check`: a path that cannot be used is said once. When the taxonomy cannot be opened, the capabilities are still checked, except for `Subject` and `Feature`, and a note says so.
4. Tests: `tests/test_yaml_source.py`, `tests/test_impossible_values.py`, two in `tests/test_validate.py`, and the guard `test_yaml_is_read_through_one_module`.
5. The record `cli/validate-a-project`, the linking guide, the changelog and the release note.

## Checks

- Against the code before the change, eleven of these tests fail: with the bare "month must be in 1..12", with `RuntimeError: Could not determine home directory`, with the same error twice, and with the old advice. With one call of `yaml.safe_load` put back, the guard fails and names its line.
- Bare `pytest`: `10347 passed, 199 skipped, 1 failed` at `de6d5623a`, on Python 3.14, the files split over eight `pytest` commands run at the same time. The one failure was `tests/test_no_node.py`, whose list of functions that may say "node" lacked a new one; it was added in `277e57ac8`, which changes that test file alone, and the file passes. The fixes after it (`dfa4b1b4c`) were tested with the 126 test files that use the changed code or read TCW's source, all passing. CI ran the whole suite on what was merged, `5a51bec77`, on Python 3.11 and 3.14: passed, both jobs and the web build (run 50423220824).
- The QA plan by hand: every scenario passed.

## What the plan or the spec got wrong

- Criterion 5 promised every other finding beside a path with an unknown user. Any error in the configuration already leaves out the work checks, which read it, so it holds for the taxonomy and the capabilities. That rule is older than this item and was left alone.
- D4 was wrong twice, and the first review found it: it looked only for the capabilities check failing as a whole, and so missed the repetition when a capability names a Subject; and it dropped the error in a check of one capability too, where nothing else had said it. Design and criteria 5 to 7 are corrected. The second review found the opposite fault in the mend: with two things wrong at the taxonomy, the one that nothing else says was dropped. A reason is now dropped only when the run has said it.
- The code was written before its tests were first run, because the computer was busy with another session's measurements. The tests were then run against the old code.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog".
- **One way to read YAML, held by a test,** over catching the error at each place that reads a file: the next place would be missed.
- **A note, and not silence,** when Subject and Feature were not checked: otherwise they would look checked.
