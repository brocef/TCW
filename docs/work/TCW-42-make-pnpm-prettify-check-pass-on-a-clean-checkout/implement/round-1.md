# Implement round 1 — Make pnpm prettify:check pass on a clean checkout, and stay passing

## What was done

On the branch `fix/batch-e`.

- CI's web job runs `pnpm prettify:check`.

## Test result

The full suite on the merged commit 28ee56f97, on macOS: 11,236 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

## What the plan or the spec got wrong

The request wanted every file formatted. The check passes already: the files were formatted, or listed in `.prettierignore` with a reason, during the work on 4.0.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- An unformatted file holds back a release too, since a release runs the same jobs. The push to `main` before it shows the failure first.
