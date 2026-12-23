# Plan — Answer open questions from the list in Claude Code

Rules 1 to 6 and criteria 1 to 21 are those of the spec, and so are the words view, field, box, strip, chosen and top line. "The mod" is the code under `hooks/mod/`. An **atom** is a value that the mod has Claude Code keep for the session. A **listener** is a function that the mod registers with `on(...)` for an event.

**Start from the branch `tcw-267-plugin-interface` after TCW-274 is merged into it,** in a worktree with its own virtual environment. This plan was written against TCW-274's unfinished branch at `c4c9b7014`. If a file named here has changed, read it again before the step.

Steps 2 to 7 each start with tests that fail for the reason the step gives, and each is one commit. `python scripts/test_mod.py` passes after each, and the mod works. Paths in new tests go through the helpers of `testing.ts`, since the tests also run on Windows.

## Settled in this plan

- **What is stored with a question.** One optional field, in `types.d.ts`:

    ```ts
    /** What the person wrote for a question in the view. */
    export type Answer = {
        /** When it was last written, changed, removed or sent. */
        at: number
        /** Not sent yet. Empty once it was sent or removed. */
        text: string
        /** When a message last answered the question. */
        sentAt?: number
        /** What was in the field, when that message did not have it. */
        missed?: string
    }
    ```

    Of two copies the one with the later `at` counts, and this terminal's own when they are equal. A removed answer stays as `text: ""`, so that another terminal's older copy does not bring it back. A new `at` is always later than the one before it, as `changeQuestions` does for the list.

- **How the 8,000 characters are counted.** An answer that has text or was sent counts as the length of `text` and `missed` in JSON, and 80 for the rest. A removed one counts as it is stored. So marking answers as sent never makes them longer, and at most 100 short answers fit. What a person types beyond that is cut.
- **Closing a question** drops `missed`, and leaves the rest of `answer`, for the same reason as a removed one.
- **Two terminals whose answers together are too long** for a file that can be read back: the terminal that writes leaves out the other's answers. They stay in the other terminal until it is closed. This needs more than 8,000 characters of answers and a full list, so the round names it as a limit, and nothing is built for it.
- **One `ui.focus` listener.** TCW-274 has one for the pane, for its lists. `pane.tsx` registers it instead, and calls the function of the place on screen: that of `browse.tsx` for a list, that of `answering.tsx` for the questions. So neither writes an atom of the other's.
- **The names of parts of the drawing.** `q 1.2` is the box of a question, for scrolling. `1.2#0` is its field, whose last number goes up when it is left with Enter, since Enter empties a field that keeps its name. `put#0` is the top line, in the same way. `read` is the button for old versions.

## The prototype

The spec was tried with a throwaway mod. It is outside the repository, in the lead session's scratch folder, and the lead gives its path: `v11/hooks/mod/` is the design of the spec, and `trial/` holds the programs that drove it. Take the behaviour from it, and not the code as it stands: it has no tests, crams its lines, and differs from the spec here:

| The prototype                                                            | The spec                                                                     |
| ------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| keeps an answer as a bare text, and saves only when both lists are equal | an answer has a time, and answers are joined question by question (rule 3)   |
| has no limit on the length                                               | 8,000 characters (rule 3)                                                    |
| tells the person to press Enter in the prompt, in the strip and top line | both say "not sent yet", and what to do with an empty prompt (rules 1 and 4) |
| starts in the first question when all have answers                       | starts in the top line then (rule 1)                                         |
| logs with `$.ui.log`                                                     | no logging                                                                   |

## What the builder must know of Claude Code

- **A drawing may not change an atom.** A key, a command, a listener or `$.clock.after` may.
- **While the person types, no atom that the drawing reads may change,** or 2.1.299 loses letters. So the text being typed has an atom of its own, `typing`.
- **A field is remembered by its place in the drawing, not by its name.** Nothing that can be chosen may appear or go away above a field while the view has the keyboard.
- **Do not listen for `ui.key`:** 2.1.299 does not know it. `ui.focus` does not report moves that the mod makes itself.
- **`$.ui.scroll`** may be asked for a part that is not drawn yet. The prototype waits 30 milliseconds with `$.clock.after`.
- **`rows: 40` in `$.ui.open`** gives the box 11 rows in 2.1.299 and 2.1.325 at 80x24. `openPane` passes it only for the questions, so the other views stay as they are.

## Steps

### 1. Try what the spec leaves open

In a copy of the prototype. Nothing in the repository changes but the spec's notes.

- **The longest list:** 160 questions of together 90,000 characters, with 8,000 characters of answers. It is drawn at once, typed in, written to the file and read back, in 2.1.299, 2.1.325 and the newest. `parts.ts` says that Claude Code draws at most 100,000 characters.
- **Page Down in a field in 2.1.334,** the first version in which TCW-274 found that it scrolls.
- **Proof:** the outcome is in the spec's notes. If the longest list is not drawn, stop and tell the lead: the view then has to leave out backgrounds or be cut into parts, which is a change of the spec.

### 2. The answers, as plain functions

- **Create** `hooks/mod/answers.ts`, which calls nothing of Claude Code:
    - `isUnsent(question)`: its answer has more than blanks;
    - `questionsToShow(list)`: open, then assumed, each by number, then closed ones that are unsent;
    - `inKeptOrder(list, rows)`: the questions of `rows` in that order, closed ones too, then those of `questionsToShow` that are not among them;
    - `unsentOf(list)`: the unsent ones, in the order of `questionsToShow`;
    - `withAnswer(list, number, text, at)`: writes, changes or removes one, and says whether it was cut;
    - `withSent(list, message, at)`: rule 5. A question is answered by a line that starts with its number and a point. `missed` is set when the message does not hold the answer's lines whole;
    - `joinAnswers(into, from, except)`: rule 3's joining. A question matches by number and text, or by number alone when `into` has no text for it, and the text then comes along. `except` is the number being typed in;
    - `textOf(questions)`: the lines for the prompt, blanks around each answer taken off;
    - `answersLength(list)`: as counted above.
- **Change** `hooks/mod/types.d.ts`: `Answer`, and `answer?: Answer` in `Question`.
- **Change** `hooks/mod/questions.ts`:
    - `waitingOrUnsent(list)`: the live questions and the closed ones that are unsent. `joinQuestions` uses it for what it brings, while `untold` and `numbers` name only live ones. It gives a problem when the answers would pass 8,000: "Nothing was brought back: your answers that are not sent would be too long together. Send or remove some first.";
    - `withoutOldTexts` leaves a closed question alone that is unsent;
    - closing drops `missed`, and adding a question measures the list without its answers against `LARGEST_LIST`.
- **Create** `hooks/mod/answers.test.ts`, and **change** `questions.test.ts`. Among them: "What do you mean by 1.2?" and "version 1.2" send nothing; `1.2.` does not answer 1.2.1, nor the other way round; two lists joined in both directions give the same answers; a removed and a sent answer win over an older text; a sent answer is never longer than it was; 9,000 characters are cut to 8,000, and not in the middle of a character written in two.
- **Proof:** these tests. The plain part of criteria 7, 12, 14, 19 and 20.

### 3. Keep and save the answers

- **Change** `hooks/mod/kept.ts`: `changeAnswers($, change)` writes the list without a new time and without `tell`.
- **Change** `hooks/mod/saved.ts`:
    - `writeList` reads the file first. When its `writer` is another, `joinAnswers` puts the file's answers in this terminal's list, before it is written. When the joined list is longer than `LARGEST_READ`, they are left out;
    - `saveAnswers($)`: with the file's list the same or newer, `joinAnswers` puts this terminal's answers in the file's list, and the file gets this terminal's `writer`. `takenBy`, `isEnded` and the list's own time stay. When another terminal wrote the file last, this terminal's list takes the file's answers too. With no file or an older list it is `writeList`;
    - `canBeBrought` and the count of `lookForLeft` use `waitingOrUnsent`, and the answer of `bring` names as "Claude gets them" only the live ones. For the others it says "Your answers to closed questions are back too: 1.1.";
    - `rowOfLeft` in `strip.tsx` says "still open" only of live ones. When only answers are left it says "2 answers not sent from your last session here · /tcw-questions back". So `left` in `Conversation` gets `answers` beside `count`;
    - `isQuestion` checks the form of `answer`.
- **Change** `hooks/mod/saved.test.ts`, with two copies of the mod on one file, as its tests for `writer` have: both of criterion 19's orders; an answer saved in B, then a question added in A; one sent in A, then one saved in B; going back, answering and ending; a file of TCW-271 without answers; a file that cannot be written. **Change** `strip.test.ts` for the row of what is left.
- **Proof:** these tests. Criteria 7, 19 and 20, and the saving part of 6.

### 4. One function writes the prompt box

- **Create** `hooks/mod/prompt.ts` with `putInPrompt($, text, before): Promise<"in" | "refused" | "unknown">`, the only code that calls `$.prompt.read` and `$.prompt.fill`. `before` is what it put there last. If those lines still stand whole in the box, the new ones take their place. Otherwise the text follows on a new line.
- **Create** `hooks/mod/prompt.test.ts`: an empty box; text before; put twice; changed in between; something typed behind a line; text on a line after; `[Pasted text #1 +39 lines]`; `$` signs in an answer; each of the three results. **Change** `testing.ts`: a stand-in for the prompt box.
- **Change** `scripts/test_mod.py`: `REFUSED` loses `$.prompt.fill`, and `problem_with` refuses it unless the report lists it as made via `putInPrompt` alone. Its text at the top says so.
- **Change** `tests/test_test_mod.py`: the two other calls stay. New cases: via `putInPrompt` passes; via another name, via that one and another, and without a name are refused.
- **Proof:** these tests. Criteria 8 and 16. Until step 6 nothing uses the function, so `claude plugin validate` does not list it yet.

### 5. A message counts answers as sent

- **Change** `hooks/mod/notes.ts`: once `next(e)` has given its result, and only when it has no `drop`, `noteAnswers` applies `withSent` with the message as the person sent it, and saves. Today it returns early when there is no note, so that path needs it too. The note itself does not change.
- **Change** `hooks/mod/notes.test.ts`: a message sent, dropped, sent while Claude works, and one from a program; and that no note, no answer of a tool and no text after a compaction holds an answer.
- **Proof:** these tests. Criteria 11, 12 and 18.

### 6. The view

The riskiest step. All it needs is there and tested.

- **Create** `hooks/mod/answering.tsx`:
    - the atoms `typing` (`{ number, text } | null`) and `answering` (`chosen`, `rows`, `visits`, `put` for the lines put last, `isPut` for whether the strip and top line say so, `said` for the last result, `cut` for the number whose answer was cut). Both are added to `PluginState` in `types.d.ts`;
    - `drawQuestions($, elements, options)`: the whole drawing of rules 1 and 2, as `drawList` in `browse.tsx` does for a list. It takes `isFocused`, `isFixed`, `isInline`, `closesOnEscape`, `scrollsFromField`, the rows and columns, the surface, and what opens an item;
    - `startAnswering($)`: sets `rows`, ends `isPut`, and chooses where the keyboard starts (rule 1);
    - `noteTyping`, `keepTyped` and `leaveQuestions`: rule 3's "When it is kept". The one second is a `$.clock.after`, and only the last one counts;
    - `noteField($, element)`: what `ui.focus` tells;
    - `putAnswers($)`: rule 4. It clears `typing` first, calls `putInPrompt`, and closes the box or the whole window when the text is in.
- **All backgrounds are shown** outside the terminal and where `scrollsFromField` is false. The `read` button is drawn in the second case only.
- **Change** `hooks/mod/pane.tsx`: `place.kind === "questions"` gives `drawQuestions`, as lists have it. The branches for questions, `isShort` and the sentence about typing a number go. `openQuestions` calls `startAnswering` before `openPane`, and `openPane` focuses the field that it names. The command's description becomes "Answer the questions that wait for you, or bring the last session's back". `ui.close` calls `leaveQuestions`.
- **Change** `hooks/mod/browse.tsx`: `followKeyboard` becomes the function that `pane.tsx` calls for a list. **Change** `register.tsx` for that, and so that `session.end` waits for `keepTyped` before `endConversation`.
- **Delete** `questionParts` and `questionsOf`, and with them `hooks/mod/listing.tsx`.
- **Create** `hooks/mod/answering.test.ts`, and **change** `pane.test.ts`, whose tests of the list for reading go or change:
    - the order of the elements stays the same while the agent closes 1.1, closes 2.1, and adds 1.4 and 3.1, and is the usual one after the keyboard has left;
    - typing 36 letters writes no atom but `typing`, and the list once, after a second;
    - Enter, Up, Down, 1, other letters in the top line, and Enter there;
    - the four ways to start: one without an answer, all answered, all sent, no question;
    - refused, unknown, put twice, and an answer changed after it was put;
    - each line that names keys, in each placement, against the keys that work there.
- **Proof:** these tests. Criteria 1 to 5, 9, 10, 13, 14, 15 and 17, as far as a test can show them.

### 7. The strip

- **Change** `hooks/mod/strip.tsx` and `pane.tsx`: `hasQuestionsBeside` becomes `hasQuestionsOnScreen`, for every size. Rule 1's first row: "2 answers not sent" at its end; after putting, "2 answers put in the prompt, not sent yet. Prompt empty? /tcw-questions" without the counts; "2 answers not sent: look in the prompt" when that does not fit. The number of answers is the last thing to be left out of the row, after "not shown". Rows of closed questions say "closed".
- **Change** `strip.test.ts`: each row at 200, 80 and 40 columns, with one and several answers, and when `isPut` ends.
- **Proof:** these tests. Criteria 7, 15 and 17.

### 8. Real sessions

In simulated terminals, with clean settings and a stand-in for the model. Take the programs of the trial. No window of any program is opened. Record each command and what the screen showed.

| Criteria     | What to run                                                                                                                                                                      |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1, 2, 3      | the three sizes and the old versions, keyboard only, and 2.1.334 at 80x24                                                                                                        |
| 4, 5         | the three sizes, 2.1.299 and 2.1.325; the list of step 1                                                                                                                         |
| 6, 7         | the newest version; Escape, `/exit` with `--continue`, a kill and `/clear` with `back` in the old ones too                                                                       |
| 8, 9, 10     | as the criteria say, each time with what the stand-in for the model got                                                                                                          |
| 11, 12, 18   | the requests to the model, compared with those for the same text typed by hand; also after `/compact`, and with a hook of a test project that refuses a message                  |
| 13, 14, 20   | the newest version                                                                                                                                                               |
| 15, 17       | the three sizes                                                                                                                                                                  |
| 19           | two terminals with one conversation: both orders of closing, then `--continue`                                                                                                   |
| other places | `/tcw-work-item`, `/tcw-progress` and `/tcw-browse` once each, since `pane.tsx` and the listener for the keyboard changed; an item opened from the questions, and `b` from there |

**Not run:** VS Code and the desktop app. They open windows, so nobody runs them without the user's yes to the lead. Windows gets the mod's tests only.

### 9. Records

- With the `capabilities-create` skill: add `plugin/answer-questions-from-the-list`. In `plugin/keep-open-questions-in-view`, the list is no longer "for reading", and a link names the new one.
- With the `taxonomy-create` skill: the Feature `claude-code-interface` also covers answering questions.
- **Proof:** `tcw validate`, and the records match `capabilities.yaml`.

### 10. Documentation Sync

The entries of `tcw work docs` that fire, through the `documentation-sync` skill:

- **Guide-Topic-Change**, `docs/guide/ai-harness.md`, "Claude's open questions in view": how to answer in the view, with its keys; that 1 in the top line puts the answers in the prompt, that the mod reads the prompt box then, and that Enter there sends them; that answers are kept in the question file as plain text; what going back does; to answer in one terminal, and why; the 8,000 characters; what versions before 2.1.334 lack. These sentences become untrue and change: "opens the whole list for reading", "You do not answer in it", and "The list only shows. It never sends a message for you or puts text in the prompt".
- **Change** `tests/test_plugin_manifests.py`: `test_the_guide_says_what_the_question_list_adds` asks for what criterion 21 names, and refuses the three old sentences.
- **Change** `.claude-plugin/plugin.json`: the description of `questions` says "read and answer them with /tcw-questions", and that your answers are in the file too.
- **Public-API** and **Any-Code-Change**: one file each in `docs/release-notes/upcoming/` and `docs/changelogs/upcoming/`, named by this item's folder. TCW-271 is not released, so its own files stay as they are.
- **Not expected to fire:** `README.md` does not name `/tcw-questions`. Contributor-Workflow-Change, Documentation-Layout-Change, Jira-Change, Skill-Driven-Component (criterion 16 forbids it), Configuration-Key-Change, Project-Setup-Change and `examples/`.
- **Proof:** the tests named here and `tests/test_documentation_layout.py`. Criterion 21.

### 11. The implement round

- Run `python scripts/run_tests.py -j 8` in the background, then `python scripts/test_mod.py`, `tcw validate`, `claude plugin validate` and the check of the formatting.
- Break each rule on purpose in a copy, one at a time, and see a test fail.
- Write `implement/round-1.md`: the results, each criterion with how it was seen, what the spec and this plan got wrong, and what was not tried.

## Verification

What no test can show is in step 8, and the round records each as seen or not seen: letters that get lost, where the keyboard is, what Enter held down does, and what the model gets. Not planned: a real model, the desktop app, VS Code, and views in a live session on Windows. The user tries everything together once all items of TCW-267 are built.

### Every criterion and its step

| Criterion | 1    | 2    | 3    | 4    | 5       | 6       | 7          | 8    | 9    | 10   | 11   |
| --------- | ---- | ---- | ---- | ---- | ------- | ------- | ---------- | ---- | ---- | ---- | ---- |
| Step      | 6, 8 | 6, 8 | 6, 8 | 6, 8 | 1, 6, 8 | 3, 6, 8 | 2, 3, 7, 8 | 4, 8 | 6, 8 | 6, 8 | 5, 8 |

| Criterion | 12      | 13   | 14      | 15      | 16  | 17      | 18   | 19      | 20      | 21  |
| --------- | ------- | ---- | ------- | ------- | --- | ------- | ---- | ------- | ------- | --- |
| Step      | 2, 5, 8 | 6, 8 | 2, 6, 8 | 6, 7, 8 | 4   | 6, 7, 8 | 5, 8 | 2, 3, 8 | 2, 3, 8 | 10  |
