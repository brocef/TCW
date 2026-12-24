# Implement round 2

It answers the rejection in `review/round-1.md`, point by point, and two more points of the lead session. The work is on
branch `tcw-281-answers`, in commits `54854aaf9` and `f851a0782`. It is not merged or pushed, and the item was not moved. "Newest" is Claude Code 2.1.358.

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

## Two more points

6. **A second or a held 1 changed the last answer:** fixed. The prompt has the keyboard as soon as it is filled, so the next 1
   is typed there. "1.3. 10" became "1.3. 101" and was sent so, in the newest and 2.1.299, in the box and beside the chat,
   with 0.05, 0.15 and 0.3 seconds between the two and with 1 held for a second. `putInPrompt` now ends the text with a line
   break. The tests were changed first, and 20 failed. In sessions of the same kind the extra 1 stands on a line of its own,
   both answers count as sent, and none is said to be missing from the message. Without an extra 1 the model gets the same
   text as before, since Claude Code takes the break at the end away. Beside the chat, 1 after a change replaces the old
   lines, with the text before them and an extra 1 after them kept.
7. **A permission question while the view is open and Claude works:** tried, nothing changed. It takes the keyboard from the
   view, and Enter or 1 then approves the command. A letter does nothing.

   | Before the question        | 2.1.299 and 2.1.325              | Newest                                          |
   | -------------------------- | -------------------------------- | ----------------------------------------------- |
   | nothing typed, or only Down | Enter and 1 ran the command      | Enter and 1 ran the command                     |
   | a letter 0.3 or 3 s before | Enter and 1 ran the command      | the question waited, and the keys went to the view |

   The box and beside the chat were alike. In `/tcw-browse` and `/tcw-work-item`, which are merged, Enter ran it too (newest).
   The spec said that such a question waits, and is corrected. Decided by the lead session: TCW-282 holds the question back while keys are pressed in the view, for all views, as its first step. This item does not wait for it, and names the limit in the spec and the guide.

## Test results

On `f851a0782`, the last commit before the one that brings this round up to date:

- `scripts/test_mod.py`: validation passed, 1190 tests passed, exit code 0. It lists both calls of the prompt box through
  `putInPrompt` alone.
- `python scripts/run_tests.py -j 4`: 11919 passed, 201 skipped in 415 s, exit code 0.

**Breaks on purpose,** each in a copy, with the test files for answering, saving, notes and the prompt, or `tests/test_test_mod.py`. All 24 are
noticed now:

| Point | Breaks                                                                                                                                                                                                                                                                                                    |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1     | 10: a cut not noted; still noted when the text fits again; a new key also while the keyboard is there (two ways); a new one again and again; none at a move; two at Enter; none after Escape (three ways). Two of them, "fits again" and "two at Enter", were noticed only after one more test was added.   |
| 3     | 2: `$.prompt.read` not checked; a second function named `putInPrompt` in `strip.tsx`                                                                                                                                                                                                                        |
| 4     | 9: "1", or a text that ends in 1, in a question's own field puts the answers in the prompt; 1.10 or 3.1.2 not known as a question (two); the height without the answer, the sent line, the text that was not sent, or both of the last (four); the button at the top only with the keyboard                 |
| 6     | 3: no line break when the text is added, or when it takes the place of the old one; one more at each time |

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

- Rule 4 said that more 1s follow the last answer in the prompt and are seen there. They changed it.
- The risk about dialogs said that a permission question waits while someone types. See point 7.
- The spec said that a line tells the person about a cut answer. It did not say what the field shows, nor that the line
  stands only under the answer cut last. Rule 3 and criterion 14 now do.
- Rule 5 did not name a queued message that is taken back.

## Records

The spec, the guide, the changelog and the release notes changed. The capability already says that the view tells of a cut
answer, and is unchanged. Nothing that Claude is told changed.

## Limits

Besides those of round 1:

- While Claude works, or a subagent in the background does, a permission question can take the keyboard from the view, and
  Enter or 1 then answers it with "Yes". In 2.1.358 it waits after a letter was typed in a field. This is so for
  `/tcw-browse` and `/tcw-work-item` too. TCW-282 will change it.
- An extra 1 that the person leaves in the prompt is sent as a line "1".
- After a queued message is taken back and deleted, its questions say that they were answered, and the view has no copy of
  the text. They stay open and can be answered again.
- After the only answer is removed, 1 leaves its old line in the prompt.
- When a second answer is cut, the line that says so leaves the first one.

## Not tried

- The whole window at 80x24, for all of this. 2.1.325 for points 1 and 6, and other versions between 2.1.299 and the newest.
- Other questions of Claude Code's, such as a plan to approve, and a permission question of a subagent.
- `/reload-plugins` while a cut text stands in a field. The note of the cut is not kept over that.
- The desktop app, VS Code, Windows, Linux and a real model.

## Added after the merge: Windows

On 2026-12-24, at `0171f4f78` of the feature branch, on Windows 11 with Claude Code 2.1.358 and Python 3.14.10:
`python scripts/test_mod.py` gave 1190 passed, exit code 0, and `tests/test_test_mod.py`, `tests/test_plugin_manifests.py` and
`tests/test_documentation_layout.py` gave 109 passed, exit code 0. These tests use stand-ins for files. Not run there: the whole Python suite, and
the views in a live session, so no answer has been written to a real file on Windows.
