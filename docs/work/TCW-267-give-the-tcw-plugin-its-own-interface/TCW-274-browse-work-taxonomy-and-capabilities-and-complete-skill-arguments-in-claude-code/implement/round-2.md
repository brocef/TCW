# Implement round 2

This answers the rejection in `review/round-1.md`, all six points. The work is on branch `tcw-274-browse`, not merged or
pushed. The lead session moves the item by hand, since TCW's own code is under change.

## The six points

1. **A second `/tcw-browse` has an empty field.** The number in the field's key now starts from the time at which the list
   was opened (`openBrowse` in `hooks/mod/pane.tsx`). So no opening shares its key with an earlier one, also after
   `/reload-plugins` and `/clear`. Tests: with another list, with the same list, and after `/clear`. They fail with the old
   key. Seen at 160x50 in 2.1.357 and 2.1.299: after typed text, from the field and from an entry, with another list, with the
   same one, after `/reload-plugins` and after `/clear`. The field was empty each time and took only the new letters.
2. **The keyboard stays on its entry when the list changes** (`stayOnEntry` in `browse.tsx`). It follows every change of a
   list, also one that an agent's `tcw` command causes. An entry's key now holds its place in the list, because Claude Code
   waits only for a key that is not drawn yet. When the entry is gone, the keyboard goes to the field, as after `b`: Enter
   there opens nothing. The spec says so in rule 4. The mod moves the keyboard only from an entry of the list on screen. Eight
   tests in `browse.test.ts` and two in `records.test.ts` hold this.
   Seen at 160x50 and 80x24 in 2.1.357 and 2.1.299: one entry more, one fewer and three more above; the entry gone; and typing
   in the field while the list was read. In 2.1.325 the first of these at 80x24. At 160x50 also an entry far down, and
   typing in the prompt while the list was read. An agent's command changed the list in 2.1.357 only. No new fault was seen
   in 2.1.299. With 1,000 items a letter still shows within 0.1 seconds, in 2.1.357 and 2.1.299 at 160x50.
3. **Titles with tabs take one row, and the characters from U+20000 to U+3FFFD count as two columns** (`linesOf` in
   `lists.ts`, `WIDE` in `texts.ts`). A test for each fails without it. Both were seen at 80x24 in 2.1.357.
4. **Records.** `plugin/turn-the-interface-off` names the suggestions, and `capabilities.yaml` declares it changed. The two
   points of round 1 that were out of date are corrected below.
5. **Suggested items come by priority,** then in the order of `tcw work list`, before the cut to 30 rows. The comparison is
   the one of `/tcw-browse` (`byPriority` in `lists.ts`). For `/tcw-work-item`, finished items still come last. The spec
   (rule 7) and the guide say it. Two tests fail without it. Seen at 160x50 in 2.1.357: `TCW-9` gives a new item with the
   highest priority first, then two with medium, then one with low.
6. **The five breaks have results,** on the final code. Tests notice four of them in the whole set of the mod's tests. In the
   fifth, "reads overlap", the check of types fails first, so no test ran there; without that check, two tests fail.

## Statements of round 1 that were wrong

- "57 different ones in the mod, all run again on the final code": five had no result yet. Point 6 gives them.
- Criteria 2 and 3 were called met, but a second opening of a list kept the old search.
- Under "Open": the change for Windows is merged in. Page Up does bring back the title of an opened term in 2.1.299, as the
  reviewer saw. Which suggestion Tab takes is now decided.
- Under "Records and documentation": `plugin/turn-the-interface-off` was left out.

## Test results

On `728910a94`, the last commit before this round, which adds only this file:

- `python scripts/test_mod.py`: 1013 passed, 0 failed, exit code 0.
- `python scripts/run_tests.py -j 4`: 11905 passed, 201 skipped in 375 s, exit code 0.
- `tcw validate`: 0 errors, 0 warnings. Prettier: every changed file is formatted.
- **Breaks on purpose** in a copy: 14 new ones for points 1, 2, 3 and 5. A test notices each. A fifteenth is not
  noticed; it is the first point under "Open". The other breaks of round 1 were not run again.

## Open

- **A move of the keyboard in the few milliseconds in which the mod looks up the entry:** the code checks for it, and no
  test shows it.
- **Between the drawing of a changed list and the move of the keyboard,** Enter could open the entry that has the old
  number. It is a short moment, and was not measured.
- **The button "whole window"** stands after the entries, so a list with more or fewer entries can give the keyboard to
  another element. This follows from how Claude Code keeps the place; it was not tried.
- **After typing in the prompt,** Ctrl+X, then Tab leads to the field and not to the last entry. That is Claude Code's own
  behaviour.
- `capabilities-start.yaml` has no start for `plugin/turn-the-interface-off`, since only TCW writes that file. The move to
  completed names it as not compared.

**Not tried:** VS Code, the desktop app, Windows and a real model; point 2 with terms and capabilities in a session, which
only tests show; an entry that is no longer among the 100 drawn; and Python 3.11, since no Python file changed.

## What the spec or the plan got wrong

- **Spec, rule 4:** it did not say what the keyboard does when the list changes. **Rule 7:** it did not give the order of the
  suggested items. Both now do.
- **Plan:** "What the building changed" has the new keys of the field and of the entries, and why.

## Documentation

- Guide-Topic-Change: `docs/guide/ai-harness.md`, on points 2 and 5. Public-API: the release notes, on point 5. The README
  needs no change. Any-Code-Change: the changelog.
- The two capabilities of this item also say what points 2 and 5 changed.
- No other entry fires.
