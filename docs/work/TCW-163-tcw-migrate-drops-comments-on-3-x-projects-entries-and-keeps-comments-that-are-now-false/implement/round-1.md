# Implement round 1 — Keep the comments on a 3.x project's related projects

## What was done

On the branch `fix/batch-d`.

- A comment on an entry of `projects:` stands above the item the entry becomes.
- The comment directly above `projects:` goes to the first of `parents:` and `children:`, and the output asks to check it.
- The editor has `block_comments`, and `SetTop` and `RemoveTop` take comment lines.

## Test result

The full suite on the merged commit 309fc2fec, on macOS: 11,194 passed, 201 skipped, none failed, on Python 3.12.13 and on 3.14.6.

Each rule of the change was broken in turn, and a test fails for each. What did nothing was removed.

## What the plan or the spec got wrong

The spec said that only the lines directly above an entry belong to it. One after an empty line does too: keeping it beside the entry is closer than losing it. Whose comment it is at the end of an entry or a relation was added after the review.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The output names only the comment that moved with the block. The others stay with their project, and a line for each would be noise.
