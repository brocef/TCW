# Implement round 2

It answers the rejection in `review/round-1.md`, point by point. The work is on branch `tcw-281-answers`, in commit
`54854aaf9`. It is not merged or pushed, and the item was not moved. "Newest" is Claude Code 2.1.358.

## The points

1. **A field shows an answer that was not kept:** fixed. `kept.ts` notes each question whose text was cut, and
   `answering.tsx` gives its field a new key once the keyboard leaves it: with Down, Up, Enter or a click, and with Escape
   beside the chat, also less than a second after the last key. The field then shows what was kept. While the keyboard is
   in it, its key stays. The note does not use `cut`, which holds only the question that was cut last. The notice still
   moves on to that one, so the guide now says: "The list says so under the question where that happened last, and once you
   leave its field, the field shows only what was kept, which can be nothing."
   The two main tests were written first and failed because the key had not changed.
2. **A queued message that is taken back:** it stays, and is named as a limit in the spec (rule 5), the guide ("Taking a
   message back") and below. No code changed.
3. **`$.prompt.read`:** `scripts/test_mod.py` holds it to the same rule as `$.prompt.fill`. A test in
   `tests/test_test_mod.py` checks that the mod declares `putInPrompt` once, in `prompt.ts`.
4. **Missing tests:** added for each rule that the review named; see the breaks below.
   **No test holds the rule about bringing the chosen question into view, in any of its cases:** after a move, for the same
   question again, or while typing. A test cannot see `$.ui.scroll`. The table in round 1 named only typing. The rule was
   seen in the sessions of round 1.
5. **After the only answer is removed, 1 leaves its old line in the prompt.** A limit; the person reads the prompt before
   sending.

## Test results

On `54854aaf9`, the last commit before this round, which adds only this file:

- `scripts/test_mod.py`: validation passed, 1188 tests passed, exit code 0. It lists both calls of the prompt box through
  `putInPrompt` alone.
- `python scripts/run_tests.py -j 4`: 11919 passed, 201 skipped in 443 s, exit code 0.

**Breaks on purpose,** each in a copy, with the test files for answering, saving and notes, or `tests/test_test_mod.py`. All 21 are
noticed now:

| Point | Breaks                                                                                                                                                                                                                                                                                                    |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1     | 10: a cut not noted; still noted when the text fits again; a new key also while the keyboard is there (two ways); a new one again and again; none at a move; two at Enter; none after Escape (three ways). Two of them, "fits again" and "two at Enter", were noticed only after one more test was added.   |
| 3     | 2: `$.prompt.read` not checked; a second function named `putInPrompt` in `strip.tsx`                                                                                                                                                                                                                        |
| 4     | 9: "1", or a text that ends in 1, in a question's own field puts the answers in the prompt; 1.10 or 3.1.2 not known as a question (two); the height without the answer, the sent line, the text that was not sent, or both of the last (four); the button at the top only with the keyboard                 |

## Real sessions

A local stand-in for the model, clean settings, and simulated terminals: the newest and 2.1.299, each in the box at 200x50 and at
160x50 in fullscreen display mode, where the view is beside the chat. The code of before showed the fault with the same
program in the newest, in both places.

- **The steps of the finding,** with Down and with Enter: 1.2 and 1.3 are empty once they are left, and only 1.1 is kept.
  While the keyboard is in 1.2, its letters and the notice are there. With Up, 1.3 and then 1.2 are empty. Met in all four.
- **Letters typed past a full answer** are gone after leaving it, in the newest in both places. In 2.1.299 they were not
  on screen before leaving either, so nothing was shown there.
- **A click** into 2.1 beside the chat empties 1.2, and typing goes to 2.1, in both versions. In the box a click does not
  move the keyboard, so it could not be tried.
- **Escape** beside the chat, 1.6 and 0.05 seconds after the last key: the field is empty, typing goes to the prompt, and
  the keyboard comes back to 1.2, in both versions.
- **Typing fast after leaving a cut field:** 20 letters, 5 to 50 ms apart, with Down and Enter in all four, and with Up
  where the cut field has one row. No letter was lost, and none went to another question or the prompt.
- **One loss, which is not from this change:** in 2.1.299, when the cut field holds some 7,900 characters and the first
  key in the next field is Ctrl+U, which empties it, the letter after Ctrl+U was lost at 5 ms between keys in the box, 5
  times of 5. The code of before lost it 5 times of 5 too. In a first run, with more sessions at once, it was also lost
  beside the chat, and in the box once at 10 ms, two letters. At 20 and 50 ms, or without Ctrl+U, none was lost, nor in
  the newest.

## What the spec and the plan got wrong

- The spec said that a line tells the person about a cut answer. It did not say what the field shows, nor that the line
  stands only under the answer cut last. Rule 3 and criterion 14 now do.
- Rule 5 did not name a queued message that is taken back.

## Records

The spec, the guide, the changelog and the release notes changed. The capability already says that the view tells of a cut
answer, and is unchanged. Nothing that Claude is told changed.

## Limits

Besides those of round 1:

- After a queued message is taken back and deleted, its questions say that they were answered, and the view has no copy of
  the text. They stay open and can be answered again.
- After the only answer is removed, 1 leaves its old line in the prompt.
- When a second answer is cut, the line that says so leaves the first one.

## Not tried

- The whole window at 80x24, 2.1.325 and other versions between 2.1.299 and the newest, for this fix.
- `/reload-plugins` while a cut text stands in a field. The note of the cut is not kept over that.
- The desktop app, VS Code, Windows, Linux and a real model.
