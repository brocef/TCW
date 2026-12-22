# Implement round 1 — No warning about packages TCW does not need

## What was done

On the branch `auto/deps`, together with the other item.

- The six packages moved to `devDependencies`, and `pnpm-lock.yaml` with them. No version changed.
- The README no longer says that an installation in Pi downloads them.
- A test holds that `package.json` lists no `dependencies`.

## Test result

`python scripts/run_tests.py` on 6f36a3493, on macOS with Python 3.14: 11585 passed, 201 skipped, none failed. The commit after it changes wording only. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

Nothing.

## Records

None.

## Rejections answered

None.

## Autonomous decisions

- Moved out of request on Brian's "Yes" of 2026-12-22 to starting both items.
