---
verdict: rejected
judges: 1
---

# Review round 1

A separate reviewer, who did not write the code and changed nothing, checked implement round 1 at `9fbff8ca1`, with sessions
of their own in simulated terminals and a stand-in for the model. The lead session checked the findings against the code and
agrees with them. "Newest" is Claude Code 2.1.358.

## What implement must do

1. **A field shows an answer that was not kept.** Must change. With the 8,000 characters used up by 1.1, type "No" in 1.2,
   Down, "Also" in 1.3, Down. The screen says "Your answer: No" under 1.2 with no word about it, and nothing was kept. The
   kept text is empty as before, so Claude Code leaves the typed letters in the field (`textToGive` and `noteField` in
   `hooks/mod/answering.tsx`), and `cut` in `hooks/mod/kept.ts` holds one number, so the notice moves on to 1.3. Give a field
   whose text was cut a new key when the keyboard leaves it, as Enter does with `visited`. It then shows what is kept.
   While the person types in it, its key must stay, or a letter is lost. The guide's sentence "the list says so" must be true.
2. **A queued message that the person takes back leaves its answers marked as sent.** Decided by the lead session: it stays,
   as a limit, and must be written down. While Claude works, a message is queued, and Up brings it back to the prompt. When
   the person then empties the prompt, the view says "You answered this at 14:05" and has no copy of the text. Keeping every
   sent text would take from the same 8,000 characters. The person had the text in the prompt and removed it there, and the
   question stays open and can be answered again. Name it in the spec, the guide and the round.
3. **The check of the prompt box leaves out `$.prompt.read`,** though the comment in `hooks/mod/prompt.ts`, the spec's rule 6
   and the changelog say that one function alone reads and fills the box. Hold it to the same rule in `scripts/test_mod.py`.
   The check goes by a function's name, so also test that `putInPrompt` is declared once.
4. **Tests are missing.** 12 of 20 breaks on purpose were not noticed. Add tests that fail for: "1" typed in a question's
   own field also puts the answers in the prompt; a number such as 1.10 or 3.1.2 taken for the top line in `noteField`; the
   height without the rows of an answer or of the line that says when it was sent; the button at the top drawn only with the
   keyboard. A test cannot see `$.ui.scroll`, so the round must say that no test holds the whole rule about
   bringing the chosen question into view, and not only the case of typing.
5. **A limit to name in the round:** after the only answer is removed, 1 leaves its old line in the prompt. The person reads
   the prompt before sending.

## Checks

The whole suite and `scripts/test_mod.py` passed at `9fbff8ca1` in the implement round, and were not run again here. The
reviewer ran ten of the mod's test files, 527 tests, in a copy. The next review needs both on the final code.

## Tried without a fault

The next answer typed 5 to 200 ms after Enter or Down, Up and Down held, Ctrl+O and back, three widths, emptying and
reopening, opening an item and `b`, Escape right after sending, `--continue`, and unusual characters put in the prompt twice.
Nothing sends a message, only 1 in the top line fills the prompt, and no text for Claude changed. The records agree with the
code but for points 1 and 2.

## Not tried

Two terminals, `/resume`, permission questions and the long lists by the reviewer, who read their code only; the builder ran
them. The desktop app, VS Code, Windows, Linux and a real model by anyone.
