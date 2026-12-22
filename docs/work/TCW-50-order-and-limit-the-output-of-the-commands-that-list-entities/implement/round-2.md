# Implement round 2 — Say how many rows there are as `gh` does it

## What was done

On the branch `auto/gh-heading`.

- With `--limit`, a line such as `Showing 2 of 5 unfinished work items in shop` stands above each project's rows, on standard output, and only when that is a terminal. With a filter it ends in `that match your search`. A pipe, a file and `--json` get the rows alone, and nothing more on standard error than without the option.
- `is_terminal` moved from `tcw/cli.py` to `tcw/output.py`, for both to use.

## Test result

`python scripts/run_tests.py` on e7e750bbe, on macOS with Python 3.14.6: 11608 passed, 201 skipped, none failed. CI run 51112440291 on the same commit passed in all eight jobs, Windows included. The rule was broken in both directions, and each filter in turn, and a test failed each time.

## What the plan or the spec got wrong

Design D5 put headings and notes on standard error. Their place among the rows is lost when the two streams are read apart, and a note did not name its project. The spec is corrected.

## Records

The six that round 1 names, and `cli/rely-on-one-output-contract`, for the one line that may stand on standard output beside the rows.

## Rejections answered

The move from qa to implement of 2026-12-22T16:34:00Z.

## Autonomous decisions

None about the pattern: Brian chose `gh`'s. Kept from his earlier choices, where `gh` differs: `-1` for no limit, `0` for no rows, and nothing said unless `--limit` is given.
