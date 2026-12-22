# Implement round 1 — Sort the board, and limit every listing

## What was done

On the branch `auto/fixes`, together with the other items of the run.

- `tcw/work/order.py`: `--sort` and `--order` of `tcw work list`.
- `tcw/limit.py`: `--limit` on the six commands that list things. The heading and the note go to standard error.
- Without the options, every listing is as before. On this repository's board, the output of the new and the old code is the same.

## Test result

`python scripts/run_tests.py` on the final commit d06118638, on macOS with Python 3.14.6: 11590 passed, 201 skipped, none failed. Eight rules were broken in turn, and a test failed for each. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

The spec and the plan of September were for TCW 3 and were written anew before any code. The second review found two cases without a test (no creation time, and several sorted rows in `--json`) and one false sentence in the guide; all are corrected.

## Records

`work/view-the-board`, `work/adopt-a-jira-ticket`, `taxonomy/browse-the-term-forest`, `taxonomy/search-terms`, `capabilities/browse-capabilities-by-status`, `capabilities/search-capabilities`.

## Rejections answered

None.

## Autonomous decisions

- That there is no default limit, and that the heading goes to standard error, is Brian's choice of 2026-12-22, "Only add options".
- Decided without the advisors, from the request and TCW 4's rule for standard output: `priority` sorts by its scale, a value outside the scale comes last, and a limit counts the rows of each project by itself.
