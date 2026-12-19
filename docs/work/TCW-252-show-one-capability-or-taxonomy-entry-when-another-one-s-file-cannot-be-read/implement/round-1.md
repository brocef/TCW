# Implement round 1 — Show one capability or taxonomy entry when another one's file cannot be read

## What was done

1. **Tests:** `tests/test_broken_neighbour.py`, one in `tests/serve/test_overrides.py`, and three in `web/client/src/ui/app.test.tsx`.
2. `FsCapabilitiesStore._record` (`tcw/store/fs.py`) reads the one declaration it needs, with `_declaration_at`.
3. The web app reads the chosen entry also when its list could not be read (`entryRead` in `web/client/src/ui/app.tsx`), and was built again.
4. The web viewer guide, the changelog and the release note.

## Checks

- Against the code before the change, seven of the Python tests fail with the neighbour's YAML error; the term and `list` tests pass, as planned. The web tests fail against the old page.
- Web: 400 tests passed, three times, with the type check, the lint and the build.
- Bare `pytest`: `10347 passed, 199 skipped, 1 failed` at `de6d5623a`, on Python 3.14, the files split over eight `pytest` commands run at the same time. The one failure was `tests/test_no_node.py`, whose list of functions that may say "node" lacked a new one; it was added in `277e57ac8`, which changes that test file alone, and the file passes. The fixes after it (`dfa4b1b4c`) were tested with the 126 test files that use the changed code or read TCW's source, all passing. CI ran the whole suite on what was merged, `5a51bec77`, on Python 3.11 and 3.14: passed, both jobs and the web build (run 50423220824).
- The QA plan by hand: every scenario passed, the fourth only after step 3.

## What the plan or the spec got wrong

- Both took the server's answer for the page. The page was read only when the list held the entry, so a list that failed hid it all the same. The spec's Design and criterion 4 now say so.
- The plan's test of an inherited capability used `--scope up`, which the spec leaves stopping. The test names the capability by its full identifier.
- An older web test asked for the browser's address in the same instant the entry appeared. The address follows a moment later, so the test now waits for it.
- The code was written before its tests were first run, because the computer was busy with another session's measurements. The tests were then run against the old code.

## Records

No capability record changes: none of them names another record as a condition.

## Autonomous decisions

- **Moving the item out of `request`.** Brian, on 2026-12-18: "Work autonomously on the backlog".
- **`list`, `search` and the wider scopes still stop**: an answer without the broken record would look complete and not be.
