# Implement round 1 — Release tags other plugins can use, and a guide for their authors

## What was done

On the branch `auto/deps`, together with the other item.

- `scripts/cut_version.py` makes `v<version>` and `tcw--v<version>`, refuses a cut whose tags are there before it changes anything, and names both in the push command it prints.
- `docs/guide/depend-on-tcw.md`, linked from the README twice. What it says Claude Code does was tried with Claude Code 2.1.356, in separate configuration folders, against copies of the repository served over HTTP.
- `docs/development/releasing.md` says how work is added to a version that is cut and not pushed.
- Two small faults of the script, found by the review and on Windows: a version with a leading zero was accepted, and files were written with Windows line endings.

## Test result

`python scripts/run_tests.py` on 6f36a3493, on macOS with Python 3.14: 11585 passed, 201 skipped, none failed. The commit after it changes wording only. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

The spec did not foresee the user who has a TCW newer than the range accepts. The install then fails until they run `claude plugin update tcw@tcw`; the guide says so.

## Records

New: `plugin/depend-on-tcw-from-another-plugin`.

## Rejections answered

None in an earlier round. Two reviews rejected the work before this round was written; their findings and answers are in the review round.

## Autonomous decisions

- Moved out of request on Brian's "Yes" of 2026-12-22 to starting both items.
- Decided by Brian on 2026-12-22: a minor version may rename or remove a skill, so the guide recommends `~4.5.0`; and only versions from 4.5.0 on get the tag.
- The second tag is made by the cut and not by the release workflow, which would need the right to write to the repository.
