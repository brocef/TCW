---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at `5ade89d27` by a separate read-only agent that did not write the code. The lead session checked findings 1 to 4
and 6 in the code, and accepts all of them.

## Checks

- `python scripts/run_tests.py -j 8`: 11885 passed, 201 skipped. `python3 scripts/test_mod.py`: 804 passed. `tcw validate`:
  0 errors. `claude plugin validate` passed.
- Real sessions in simulated terminals in 2.1.299, 2.1.325 and 2.1.357, with a stand-in for the model.
- Documentation entries: each that applies was done, apart from the texts in finding 5.
- Not tried: VS Code, the desktop app, Windows, a real model, a real Jira project.

## What implement must do

1. **Do not take any stage name in the output for the item's new stage** (`hooks/mod/moves.ts`). After a refused move,
   `ls` of the item's folder prints `spec` and `plan`, and another item's move prints its own stage. The footer and the
   shared entry then give a wrong stage, without "not moved", and later lists do not correct it. Rule 4 has the same gap.

Small, in the same round:

2. A stage read by the view hides a later return to the stage before it (`hand.ts`, `noteRead`).
3. A move whose output was thrown away is called "not moved" while Jira's list is late (`moves.ts`).
4. The view offers "Enter: open" for an item that has only a parent, which the view does not show (`pane.tsx`).
5. The setting's text, and two sentences of the guide.
6. The shared entry says "blocked" after the blocker was read as completed (`reading.ts`).
7. A test for `corrected.clear()` in `items.ts`: removing it goes unnoticed.

## Criteria

- Met, in the reviewer's own sessions: 1, 2, 3, 5 to 10, 12, 15, 17, and 11 for two minutes each.
- 13: met for criteria 2, 4, 5 and 7 as far as they ran in 2.1.299.
- 14: met. 18 and 19: met by tests, as the spec plans. 16: withdrawn.
- **4: its named cases are met, but finding 1 breaks rule 3,** which says that the label shows the item's stage.

Left as it is: `timeout 60 tcw …`, `uv run tcw …` and `bash -c "tcw …"` are not recognised. Nothing wrong is shown then, and
the last item stays.
