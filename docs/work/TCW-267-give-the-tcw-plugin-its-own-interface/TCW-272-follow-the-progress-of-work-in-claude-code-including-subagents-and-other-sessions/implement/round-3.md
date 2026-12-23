# Implement round 3

This answers `review/round-2.md`. Written by the lead session.

- **Where a move's outcome is not clear, the mod reads the item itself once** (`moves.ts`, `hand.ts`). Before, an unchanged
  list decided, and Jira's list can be late. This settles points 1 and 2, and every other form of command that hides the
  outcome. It also says a refusal that round 2 left unsaid, as after `tcw work advance A | tail -2; ls <folder>`. The cost is
  one `tcw work show` after such a command, and none after a plain move or a plain refusal.
- What was read is not used once another move came meanwhile. If the item cannot be read, nothing is said.
- Rule 4 of the spec has dated lines. They replace those of round 2 on an unchanged list.
- Point 3 has a test.

## Checks

- `python3 scripts/test_mod.py`: 824 passed. Seven breaks of the new code, each in a copy: all noticed.
- Real sessions in simulated terminals, with a stand-in for the model. With a stand-in for Jira whose list is late, in 2.1.357
  and 2.1.299: a second try with `--force` and a return with `--to spec` show the real stage. In 2.1.357, a move with its
  output thrown away does too, and with the real `tcw` the three commands of round 1 show the real stage and say that the
  move was refused.
- The review round gives the result of the whole suite.
