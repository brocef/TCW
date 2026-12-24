# Implement round 3

The second review found nothing that had to change before the merge, and four smaller points. The lead session, which wrote
this round, corrected two of them in `3eccb5e1e`.

- **An item named in full comes first among the suggestions.** Since round 2 sorted them by priority, `9` and Tab could take
  APP-92 and not APP-9. Now an item whose key, key's number or folder's name is the typed word comes first, then the others by
  priority. The spec (rule 7), the guide and the capability say so.
- **A text and Enter that arrive at once** made the mod note the wrong entry as the one with the keyboard, so that the next
  reading of the list moved the keyboard to the field. Enter now looks up the first match after the text was kept
  (`goToFirst` in `hooks/mod/browse.tsx`).

A test for each fails without the change. Neither was seen in a session, and no separate reviewer has read them yet: the
review of all items of TCW-267 together will.

## Test results, on `3eccb5e1e`

- `python scripts/test_mod.py`: 1015 passed, 0 failed, exit code 0.
- `python scripts/run_tests.py -j 4`: 11905 passed, 201 skipped in 396 s, exit code 0.
- `tcw validate`: 0 errors, 0 warnings. Prettier: clean.

## Limits that stay

- **The button "whole window"** stands after the entries. The reviewer tried what round 2 had not: when the list gets one
  entry more while the keyboard is on that button, the keyboard goes to the last entry, and with fewer entries to nothing.
  It needs a narrow pane beside the chat or the small box, and a change at that moment. Opening an entry only reads, and `b` goes back.
- **No test shows** the check in `stayOnEntry` for a move of the keyboard while the mod looks up the entry.

## On Windows

Reported on 2026-12-23 by the session on the Windows computer, at `180a442a4`, with Claude Code 2.1.357 and Python 3.14.10 on
Windows 11: `python scripts/test_mod.py` 1015 passed, exit code 0, and the five Python test files that this item changed 187
passed, exit code 0. Not run there: the whole Python suite, and `/tcw-browse` in a live session.
