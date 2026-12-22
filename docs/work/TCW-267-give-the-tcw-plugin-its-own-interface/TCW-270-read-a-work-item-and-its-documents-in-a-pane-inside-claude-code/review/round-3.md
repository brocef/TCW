---
verdict: accepted
judges: 3
---

# Review round 3

A separate read-only agent, which wrote none of the code, reviewed `386dc34b5..3ca691c5d` and
then the fixes for its own findings at `99619f399`. The lead session checked each finding
against the code. One commit came after, `de5d231b9`, which only widens two time limits in
tests; no separate agent looked at it.

## Checks

- `python scripts/run_tests.py -j 10` at `99619f399`: 11650 passed, 201 skipped in 426 s, in 94 parts, 10 at a time.
- `python3 scripts/test_mod.py` at `de5d231b9`: 184 passed, 0 failed.
- `tcw validate`: 0 errors (by the reviewer, at `3ca691c5d`).
- Real sessions in a simulated terminal, by the reviewer in 2.1.299, 2.1.330, 2.1.333 and
  2.1.356, and by the lead session on the final code in 2.1.299 and 2.1.356.
- The `documentation-sync` skill was invoked over the whole change. Nothing is outstanding.

## The findings of round 2

All eight are fixed. Finding 5 was at first fixed only for reads asked for by the same name;
see 1 below.

## Findings of this round, all fixed during it

1. An item opened by its key before the list was there, and again after, was read under two
   names, so a late first answer could replace the newer text. Reads are now put in order by
   the item (`hooks/mod/reading.ts`). The test failed first.
2. Three guards had no test. Each now has one that fails without it.
3. The last paragraph of the spec said the mod never asks an older version for the whole
   window. It does ask, and the pane stays in its small box. The spec now says so.
4. Two timing tests failed once each on a busy machine. Their limits are now 3 seconds.

## Left as they are

- `[TCW-27]: done`, with one word after the colon, is taken for a link's address and gets no
  title.
- When a read fails while another item is on screen, going back does not show the failure.

## Criteria

| Criterion | Verdict | Evidence |
| --------- | ------- | -------- |
| 1, 2      | met     | Implement round 1 ran the four versions; this round changes no manifest |
| 3         | met     | `register.test.ts`, and a new test for a message outside a project |
| 4         | met     | Seen at 80x24 in four versions; 160x50 by tests and earlier rounds |
| 5         | met     | Tests; the real click is from earlier rounds |
| 6         | met     | `picker.test.ts`; the list also seen in real sessions |
| 7         | met     | `replies.test.ts`, and about 75 texts of the reviewer's own |
| 8 to 11   | met     | Earlier reviews and the suite; this round changes no CLI code |
| 12        | met     | Tests; the ten idle minutes are from implement round 1 |
| 13        | met     | Tests; the real 4.4.2 is from implement round 1 |
| 14        | met     | `parts.test.ts` and `pane.test.ts` |
| 15        | met     | `test_mod.py` lists the calls the mod makes |

The reviewer called 1 and 2 not checkable in its own run, and relied on the earlier rounds.

Not checked: Windows, Python 3.11 since the merge, the desktop app, VS Code, and a real
iTerm2, which was only imitated.
