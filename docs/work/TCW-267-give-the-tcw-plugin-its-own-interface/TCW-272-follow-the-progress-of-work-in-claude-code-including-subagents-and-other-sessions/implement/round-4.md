# Implement round 4

This answers `review/round-3.md`. Written by the lead session.

1. **The stage that `--to` names is known** (`commands.ts`), and a printed stage counts when it is that one (`moves.ts`).
   Of several tries to move one item, not each has to print a stage. Both also hold in another folder, where the item
   itself is not read.
2. **A list is taken for late for one minute only** (`hand.ts`), except after a move in another folder.
3. **Tests** for the three breaks.

Rule 4 of the spec has dated lines.

**Known limit:** when someone else sends the item back within a minute of this session's own move, and this session then
moves it again, the footer says "not moved", since a late list and a real return look the same in that time. It stays until
the item reaches another stage or another item is in hand (corrected after review round 4).

## Checks

- `python3 scripts/test_mod.py`: 832 passed. Twelve breaks of the new code, each in a copy: eleven were noticed by a test,
  and one did not pass the type check, so it showed nothing. Another break covers the same line.
- Real sessions in simulated terminals, with a stand-in for the model. With the real `tcw` and two checkouts, a refusal and
  then a return with `--to spec` are right in 2.1.357 and 2.1.299. All failing cases of rounds 1 and 2 are right again.
- The review round gives the result of the whole suite.
