# Implement round 1 — A branch for one run of tcw project provision

## What was done

On the branch `auto/next`, together with the other five items of the run.

- `tcw project provision --branch <id>=<branch>` and `--try-branch <branch>`.
- With either, the clone is made without files, the branch is looked up in it, and its files are written once, before the clone is put in its place (`_check_out_branch` in `tcw/store/fs.py`).
- A project that `--branch` names and that is here already is refused before any store is fetched.

## Test result

`python scripts/run_tests.py` on the final commit 42aba73d1, on macOS with Python 3.12: 11703 passed, 201 skipped, none failed. The results on Windows and in CI are in the review round.

## What the plan or the spec got wrong

The first two versions asked the repository with `git ls-remote` beforehand. git reads other settings then than for a clone. The spec now says to look in the clone.

## Records

`cli/fetch-a-project-that-is-not-on-this-machine`. The declaration first named `cli/provision-declared-stores`; it was corrected during implement, so `capabilities-start.yaml` holds that one.

## Rejections answered

None in an earlier round. Three reviews rejected the work before this round was written; their findings and answers are in the review round.

## Autonomous decisions

- Moved out of request on Brian's choice of 2026-12-22 for this run.
- An option of `provision`, and not a variable or a global option: reading commands must not start to fetch. The advisor agreed.
- After the third rejection the session stopped and asked. Brian answered on 2026-12-22: "fold in a fix and merge all six together".
