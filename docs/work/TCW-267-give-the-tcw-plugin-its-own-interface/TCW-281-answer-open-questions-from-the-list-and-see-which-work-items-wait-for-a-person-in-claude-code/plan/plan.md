# Plan — Answer open questions from the list in Claude Code

Rules 1 to 6 and criteria 1 to 21 are those of the spec, and so are the words view, field, box, strip, chosen and top line. "The mod" is the code under `hooks/mod/`. An **atom** is a value that the mod has Claude Code keep for the session. A **listener** is a function that the mod registers with `on(...)` for an event.

**Start from the branch `tcw-267-plugin-interface` after TCW-274 is merged into it,** in a worktree with its own virtual environment. This plan was written against TCW-274's unfinished branch, and its line numbers are those of `31ce767b3`. If a file named here has changed, read it again before the step.

Steps 2 to 7 each start with tests that fail for the reason the step gives, and each is one commit. `python scripts/test_mod.py` passes after each, and the mod works. Paths in new tests go through the helpers of `testing.ts`, since the tests also run on Windows.

## Settled in this plan

- **What is stored with a question.** One optional field, in `types.d.ts`:

    ```ts
    /** What the person wrote for a question in the view, or only the mark that it was sent or removed. */
    export type Answer = {
        /** When it was last written, changed, removed or sent. */
        at: number
        /** Not sent yet. Left out once it was sent or removed. */
        text?: string
        /** When a message last answered the question. Only while the question waits. */
        sentAt?: number
        /** What was in the field, when that message did not have it. Only while the question waits. */
        missed?: string
    }
    ```

    An answer without `text` and `missed` is a **mark**. A new `at` is `Math.max(now, last at + 1)`.

- **One rule for joining, in one function.** `joinAnswers(into, from, except)` is used wherever two lists meet: when a list is written, an answer saved, a conversation met, and a session ended. Of two answers the one with the later `at` counts, and that of `into` when they are equal. So no place may put one list in the place of another without it, but for the two that rule 3 of the spec names: a message sent after going back, and `writeList` when this terminal wrote the file last.
- **No change gives back the same list object.** `withAnswer`, `withSent` and `joinAnswers` return the list they were given when nothing changes. That is how a caller knows that nothing has to be written, and it keeps an empty or unchanged field from getting a new `at`.
- **Two limits, and what each function does with them.** All lengths are of the JSON text.
    - `MOST_TYPED = 8_000` is for what a person types. `typedLength(questions)` adds up, for each answer with `text` or `missed`, both of them and 80. A mark counts 0. The longest that the rest of an answer can be stored with is 75, so sending never makes one longer than it was counted. Only `withAnswer` cuts, and `joinQuestions` refuses when there are unsent answers here. The room for one answer is 8,000 less the others, or its own counted length now if that is more.
    - `LARGEST_WITH_ANSWERS = 99_500` is for the whole list. `fitted(list)` brings a list that is longer down to it: it takes away the `answer` of marks, the oldest first, and then that of answers with `missed`, never one that is not sent. Every function that gives a changed list ends with it: `addQuestions`, `closeQuestions` after each closing, `joinQuestions`, `withAnswer`, `withSent`, `joinAnswers`.
    - `isTooLong(list)` takes the place of the three comparisons with `LARGEST_LIST` in `questions.ts` (`:132`, `:193`, `:248`). It is true when the list without any `answer` passes `LARGEST_LIST`, or the whole one `LARGEST_WITH_ANSWERS`. The first keeps answers out of Claude's 90,000. The second matters only after two terminals joined more than 8,000.
    - Why 99,500: closing questions, which is never refused, can take a list of 90,000 to about 90,400, and with 8,000 that leaves room for about a thousand characters of marks. The last 500 are for closings after a join.
- **Closing a question** as answered or withdrawn keeps `{ at, text }` of an unsent answer, and `{ at }` of any other. The `at` does not change. Closing as assumed changes nothing in the answer.
- **A question closed long ago** keeps its number, its state and the mark. `withoutOldTexts` treats a closed question without `closed` as one closed longest ago, so that one which got its text back by joining, or was brought back, loses it again after its answer was sent.
- **Two terminals whose joined list would pass 99,500:** `joinAnswers` returns `into` as it was. The other's answers stay in the other terminal, and the file has those of the terminal that wrote last. The round names this as a limit, and nothing is built for it.
- **Three more limits of two terminals, for the round, with nothing built for them.** An answer to a question that the file no longer has is lost at the end of that terminal, as the spec says. A letter typed in 1.1 and deleted again within a second in which Claude adds a question can take the other terminal's answer to 1.1 out of the file, because of `except`; the other terminal still has it. In a constructed list of 1,880 very short questions with 156 joined answers, closing all of those gave 100,886 characters, more than can be read back.
- **Where the text being typed is kept.** The atoms `typing` and `cut` are in `kept.ts` and not with the view, since `saved.ts` and `notes.ts` need `keepTyped`, and the view needs `saved.ts`.
- **A test cannot call the mod's functions that read an atom:** Claude Code refuses that to a test file. Such functions are tested through the event that uses them. `testing.ts` gets `give(key, value)` for it, which puts a value where an atom is read, as `goBackTo` does for the list.
- **One `ui.focus` listener.** TCW-274 has one for the pane, for its lists. `pane.tsx` registers it instead, and calls the function of the place on screen: that of `browse.tsx` for a list, that of `answering.tsx` for the questions. So neither writes an atom of the other's.
- **The names of parts of the drawing.** `q 1.2` is the box of a question, for scrolling. `1.2#0` is its field, whose last number goes up when it is left with Enter, since Enter empties a field that keeps its name. `put#0` is the top line, in the same way. `read` is the button for old versions.

## What the building changed

Steps 1 to 5 were built on 2026-12-23. Where this section and a step differ, this section holds.

- **Page Down scrolls from a field from 2.1.337 on,** and not from 2.1.334. `SCROLLS_FROM_A_FIELD_SINCE` is corrected, with its test for `/tcw-browse` and the sentence in the guide. So in step 8, try 2.1.336 and 2.1.337 at 80x24 in place of 2.1.334, and in step 10 the guide names 2.1.337.
- **A view with several hundred questions that were answered and not closed can pass the 100,000 characters** that Claude Code draws; the spec's notes have the numbers. Decided by the lead on 2026-12-23: with more than 100 of them, each says only "Sent at 14:05." (rule in the spec). Step 6 builds it. Test at 100 and at 101. Then draw these lists, with all questions answered and none closed, in 2.1.299 and the newest, and reach the last question: 900 short ones, 300 of 220 letters, 450 of 120 letters, and exactly 100 near 90,000 characters with 8,000 characters typed in others. If one is still cut off, tell the lead.
- **`keepTyped` runs one after another.** While a message keeps the text, the end of the session would otherwise find `typing` empty and the list still without the text, and write the file so.
- **`cut` keeps its number** until that same answer fits, also while another question is answered.
- **`putInPrompt` gives `unknown`** when Claude Code answers "unanswered" or the call fails, and `refused` for every other reason. When the box cannot be read, it puts nothing there and gives `refused`.
- **The mod starts once for each time it is loaded,** so a test cannot start it a second time to save an answer. The end of the session does that. What `saveAnswers` does while another terminal wrote last could be tested in step 3 after all, with a file that changes while a message is on its way.
- **A message that answers a question always gets a note too,** since each number that counts as an answer is one that the note names. So the case "without a note" of step 5 cannot occur. `noteAnswers` has no early return all the same.
- **`saveAnswers` does not look at `isForeign`:** such a file counts as none, and `writeList` leaves it alone.
- **`$` in a test has no `$.prompt.read`.** `prompt.test.ts` gives `putInPrompt` one of its own. Through the mod, the stand-in `box` of `testing.ts` answers both calls.

Steps 6 to 10 were built on 2026-12-23 and 24:

- **Steps 6 and 7 are one commit.** The strip and the view ask each other whether the answers are in the prompt.
- **`sizeOf` counts one more for each question and each answer,** as Claude Code 2.1.358 does; see the spec's notes.
- **`endPut` became `noteSent`.** It also empties the field with the keyboard when the message answered its question.
- **A field that is being typed in keeps the text it was given,** `textToGive` in `answering.tsx` and `isJustTyped` in `kept.ts`. The spec's rule 3 says why.
- **A question is brought into view after it is drawn as the chosen one,** 30 and 200 milliseconds later. The background of the one before is gone only then, and with one wait after the move the chosen question was sometimes out of sight.
- **`closesOnEscape` in the options of `drawQuestions` is `close`,** a function or null. It also notes that the pane is closed, since Claude Code does not tell a mod of what the mod closes itself.
- **`isPut` is false when Claude Code did not say** whether the text arrived, and the top line then says to look.
- **`isBeside` of the pane's atom is `isOpen`,** since the strip is away in every size.
- **The part of the view that scrolls has no space at its right,** unlike the other views. The spec's notes say why.
- **`cut` is also shown for an answer with no room at all.** `forgetCut` ends that at the next message that leaves nothing of it.
- **The shorter line "Sent at 14:05." is followed by the text that the message did not have,** as the longer one is.

## The prototype

The spec was tried with a throwaway mod. It is outside the repository, in the lead session's scratch folder, and the lead gives its path: `v11/hooks/mod/` is the design of the spec, and `trial/` holds the programs that drove it. Take the behaviour from it, and not the code as it stands: it has no tests, crams its lines, and differs from the spec here:

| The prototype                                                            | The spec                                                                     |
| ------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| keeps an answer as a bare text, and saves only when both lists are equal | an answer has a time, and answers are joined question by question (rule 3)   |
| has no limit on the length                                               | 8,000 characters (rule 3)                                                    |
| tells the person to press Enter in the prompt, in the strip and top line | both say "not sent yet", and what to do with an empty prompt (rules 1 and 4) |
| starts in the first question when all have answers                       | starts in the top line then (rule 1)                                         |
| logs with `$.ui.log`                                                     | no logging                                                                   |
| asks for 40 rows                                                         | 1,000 (rule 2)                                                               |
| `notes.ts` marks answers only when Claude gets a note                    | also without one (rule 5)                                                    |

## What the builder must know of Claude Code

- **A drawing may not change an atom.** A key, a command, a listener or `$.clock.after` may.
- **While the person types, no atom that the drawing reads may change,** or 2.1.299 loses letters. So the text being typed has an atom of its own, `typing`.
- **A field is remembered by its place in the drawing, not by its name.** Nothing that can be chosen may appear or go away above a field while the view has the keyboard.
- **Do not listen for `ui.key`:** 2.1.299 does not know it. `ui.focus` does not report moves that the mod makes itself.
- **`$.ui.scroll`** may be asked for a part that is not drawn yet. The prototype waits 30 milliseconds with `$.clock.after`.
- **`rows: 1000` in `$.ui.open`,** as a constant `ROWS_WANTED`, gives the box as many rows as its text needs, up to what the window has room for. Tried on 2026-12-23 with the prototype: 11 rows at 80x24 in 2.1.299 and 2.1.357, and 77 in a window of 90 rows in 2.1.325 and 2.1.357. With 40, 2.1.325 gave 40 there. `openPane` passes it only for the questions, so the other views stay as they are.
- **`/reload-plugins` ends the mod's timers and keeps its atoms.** What was being typed is then in `typing`, with nothing left to save it, until `start` does.
- **`claude plugin validate` names, for each call, the innermost function with a name that makes it,** and not the one that calls that function. Tried on 2026-12-23 in 2.1.357: see step 4.

## Steps

### 1. Try what the spec leaves open

In a copy of the prototype. Nothing in the repository changes but the spec's notes.

- **The longest list:** 160 questions of together 90,000 characters without answers, with 8,000 characters of answers, and marks up to 99,500 in all. It is drawn at once, typed in, written to the file and read back, in 2.1.299, 2.1.325 and the newest. `parts.ts` says that Claude Code draws at most 100,000 characters.
- **Page Down in a field in 2.1.334,** the first version in which TCW-274 found that it scrolls.
- **Proof:** the outcome is in the spec's notes. If the longest list is not drawn, stop and tell the lead: the view then has to leave out backgrounds or be cut into parts, which is a change of the spec.

### 2. The answers, as plain functions

- **Change** `hooks/mod/types.d.ts`: `Answer`, and `answer?: Answer` in `Question`.
- **Change** `hooks/mod/questions.ts`, which `answers.ts` imports and not the other way round:
    - new: `isUnsent(question)`, its answer has more than blanks; `typedLength`, `fitted`, `isTooLong` and `LARGEST_WITH_ANSWERS`, as settled above; `waitingOrUnsent(list)`, the live questions and then the closed unsent ones, each by number; `atClosing(answer)`, what closing keeps; `isLive` is exported;
    - `addQuestions`, `closeQuestions` and `withoutOldTexts` as settled above. `withoutOldTexts` leaves an unsent one whole;
    - `joinQuestions` brings `waitingOrUnsent(from)`. Of an answer it brings only an unsent one, as `{ at, text }`, and never `sentAt`, `missed` or a mark. It leaves out `closed`: a place from another list would make those closed here look old and lose their texts. `untold` and `numbers` name only live ones, and a new `closed: string[]` in `Joined` the others. When the brought answers have a length, one here is unsent, and `typedLength` of both together passes 8,000, the problem is: "Nothing was brought back: your answers that are not sent would be too long together. Send or remove some first." Without an unsent one here nobody could follow that, so then only `isTooLong` refuses;
- **Create** `hooks/mod/answers.ts`, which calls nothing of Claude Code:
    - `questionsToShow(list)`: open, then assumed, each by number, then closed ones that are unsent;
    - `inKeptOrder(list, rows)`: the questions of `rows` in that order, closed ones too, then those of `questionsToShow` that are not among them;
    - `unsentOf(list)`: the unsent ones, in the order of `questionsToShow`;
    - `withAnswer(list, number, text, now)`: writes, changes or removes one, and says whether it was cut. Blanks alone are no text. `sentAt` and `missed` stay until the next message with this number. It cuts between characters, also when one is written in two;
    - `withSent(list, message, now)`: rule 5. The numbers are those that `/^[ \t]*(\d+(?:\.\d+)+)\.(?![.\d])/gm` finds. A live question with one of them gets `{ at, sentAt: at }`, also when its field was empty, and `missed` when it was unsent and the message does not hold its lines whole. A closed unsent one gets `{ at }`, also when the line was changed, since it then leaves the view. Another closed one stays as it is;
    - `joinAnswers(into, from, except)`: takes from `from` each answer that is later. Two questions with the same number match when their texts are the same, or when either has none. The text comes along when `into` has none and the answer is unsent. A question that is closed in `into` gets `atClosing` of the answer. `except` is the number being typed in, whose answer stays;
    - `textOf(questions)`: the lines for the prompt, blanks around each answer taken off.
- **Create** `hooks/mod/answers.test.ts`, and **change** `questions.test.ts`. Each of these fails without its rule:
    - sending: "What do you mean by 1.2?", "version 1.2" and "1.2 yes" send nothing; `1.2.` does not answer 1.2.1, nor the other way round; "1.2. Yes" marks 1.2 also with an empty field; a changed line keeps `missed`;
    - joining: two lists joined in both directions give the same answers; 1.1 sent in one list and closed with 20 later ones, and unsent in the other, is unsent in neither direction; an answer to a question whose text the other list dropped comes with its text, and the text goes again after sending and one more closing; the number in `except` is left alone;
    - lengths: 9,000 characters are cut to 8,000 as counted, and not inside a character written in two; after 120 answers were sent, 7,000 characters are not cut; answers of 3,000, 1,800 and 4,900 joined are whole, the first can change one letter uncut, and is cut to 3,000 with one letter more; in a list of 160 questions at 90,000 with an answer of 7,900, a message that names the other 159 leaves at most 99,500 and the 7,900 whole. In a list past 99,500 with marks of two different times and one `missed`, the older marks go first, and `missed` only after all marks;
    - the limit of 90,000: with 7,900 characters of answers, closing as assumed, adding and bringing back do what they do without the answers;
    - bringing back: past 8,000 it says why, and works after the unsent ones here were removed; 10,000 characters of answers come back whole into an empty list; what was sent comes without `answer`; one brought closed question with a high `closed` does not take the texts of those closed here at the next closing;
    - each function gives back the same object when nothing changes, also for blanks in an empty field.
- **Proof:** these tests. The plain part of criteria 5, 7, 12, 14, 19 and 20.

### 3. Keep and save the answers

- **Change** `hooks/mod/kept.ts`:
    - `changeAnswers($, change)` writes the list without a new time and without `tell`;
    - the atoms `typing` (`{ number, text } | null`) and `cut` (the number whose answer was cut, or null), both added to `PluginState` in `types.d.ts`;
    - `keepTyped($)`: when something is in `typing`, empties it, puts it in the list with `withAnswer`, and sets `cut`. It gets the time first, and takes the text inside the `update` that empties the atom: a key that arrives while it waits for the clock would otherwise be emptied unread. It does not write the file.
- **Change** `hooks/mod/saved.ts`:
    - `writeList` reads the file first. When its `writer` is another, `joinAnswers` puts the file's answers in this terminal's list, with the number in `typing` as `except`, before that list is written;
    - `saveAnswers($)`, in its turn like all work on files:
        1. No ID, a file of a newer form, or no file and no question here: nothing. An empty list must not get a file, since a conversation with one is not told what the last session left.
        2. No file, or the file's list is older: `writeList`, with the file as `held`.
        3. Otherwise `joinAnswers(file's list, own list)`, without an `except`. When another terminal wrote the file last, this terminal's list takes the file's answers too, with the `except`. Only when the joined list is another object than the file's is it written, with this terminal's `writer`, `isEnded: false` and a new `savedAt`. `takenBy` and the list's own time stay. `savedAt` is renewed because it says when the session was last used, as `beforeMessage` has it: a session in which a person typed answers and that was then killed is the last one, and `back` offers it;
    - `meet` (`:180`) replaces this terminal's list with `joinAnswers(file's list, own list)`, not with the file's. The other case, a file with an older list, needs nothing: `writeList` below has a new `writer` there, and so joins;
    - `endConversation` calls `keepTyped` first. With a file, it makes `joinAnswers(file's list, own list)` before the checks at `:259`. When another terminal wrote last, it returns only if that is the file's own list object. When this one wrote last and has the newer list, `writeList` as today. In all other cases (`:267`) it writes the file with the joined list and this terminal's `writer`, and `isEnded: true`. So there is one write, as today, since an exit has little time;
    - `canBeBrought` and `lookForLeft` use `waitingOrUnsent`. `left` in `Conversation` gets an optional `answers` beside `count`, which still counts only live ones;
    - `bring` (`:419`) answers `NOTHING_LEFT` only when `numbers` and `closed` are both empty. Today it returns there after the list was changed, before `writeList`, `takenBy` and `keepCounts`. With live ones its answer is the one of today, and with closed ones after it "Your answers to closed questions are back too: 1.1." With closed ones alone it is "Your answers to closed questions are back: 1.1.";
    - `isQuestion` checks the form of `answer`.
- **Change** `hooks/mod/strip.tsx`: `rowOfLeft` says "still open" only of live ones. When only answers are left it says "2 answers not sent from your last session here · /tcw-questions back".
- **Change** `hooks/mod/register.tsx`: `start` calls `keepTyped` after `meetConversation`, and then `saveAnswers` without waiting for it.
- **Change** `hooks/mod/testing.ts`: `give(key, value)`, for `questions`, `typing` and `cut`.
- **Change** `hooks/mod/saved.test.ts`. The other terminal is a file with another `writer`, as in its tests today. An answer comes from `give("typing", ...)` and then an event: a start, an end, a question that Claude adds:
    - a file that cannot be written while an answer is saved: it is there after the end, and after the conversation is met again, in the file and in the list;
    - what is being typed is in the file after the end, also when another terminal wrote last, and after a start with something in `typing`;
    - an end with nothing typed leaves another terminal's file as it is;
    - a key that arrives while `keepTyped` waits for the clock is kept;
    - an answer to 1.2 saved elsewhere, 1.1 being typed here, then a question added here: the file has the other's 1.2 and not yet 1.1;
    - after going back to before 1.1 was sent, with 1.1 and 24 others closed in the file, an answer to 1.2 and the end leave 1.1 sent in the file, and 1.2 there;
    - `isEnded`, `savedAt`, `takenBy` and the list's time after an answer was saved;
    - `back` with one closed question and its answer: the words, the new session's file, and `takenBy` in the old one;
    - a start with an empty list and no file makes no file. The tests for this are there, and fail without the first rule of `saveAnswers`;
    - a file of TCW-271 without answers, and one whose `answer` has a wrong form.
- **Change** `strip.test.ts` for the row of what is left.
- **Proof:** these tests. Criteria 7, 19 and 20, and the saving part of 6. What `saveAnswers` does while another terminal wrote last can only be reached from the view, so its test is in step 6.

### 4. One function writes the prompt box

- **Create** `hooks/mod/prompt.ts` with `putInPrompt($, text, before): Promise<"in" | "refused" | "unknown">`, the only code that calls `$.prompt.read` and `$.prompt.fill`. `before` is what it put there last. If those lines still stand whole in the box, the new ones take their place. Otherwise the text follows on a new line.
- **Create** `hooks/mod/prompt.test.ts`: an empty box; text before; put twice; changed in between; something typed behind a line; text on a line after; `[Pasted text #1 +39 lines]`; `$` signs in an answer; each of the three results. **Change** `testing.ts`: a stand-in for the prompt box.
- **Change** `scripts/test_mod.py`: `REFUSED` loses `$.prompt.fill`, and `problem_with` refuses it unless every place where the report names it reads `$.prompt.fill (via putInPrompt)`. Its text at the top says so. The command's own output, tried on 2026-12-23 in 2.1.357:

    | How `$.prompt.fill` is called                                                   | What is printed                          |
    | ------------------------------------------------------------------------------- | ---------------------------------------- |
    | in `putInPrompt`, which `putAnswers` calls; also in an arrow function inside it | `$.prompt.fill (via putInPrompt)`        |
    | in `putInPrompt` and in a function `other`                                      | `$.prompt.fill (via other, putInPrompt)` |
    | in `putInPrompt` and in a listener without a name                               | `$.prompt.fill`, with no name at all     |
    | in a function `inner` that `putInPrompt` calls                                  | `$.prompt.fill (via inner)`              |
    | through `const p = $.prompt`                                                    | the validation itself fails              |

    So the call stands in `putInPrompt` itself, and not in a named function of its own. The list goes over several lines that each start with `register.tsx calls:`, and all are read.

- **Change** `tests/test_test_mod.py`: the two other calls stay. New cases: via `putInPrompt` passes; via another name, via that one and another, and without a name are refused.
- **Proof:** these tests. Criteria 8 and 16. Until step 6 nothing uses the function, so `claude plugin validate` does not list it yet.

### 5. A message counts answers as sent

- **Change** `hooks/mod/notes.ts`: once `next(e)` has given its result, and only when it has no `drop`, `noteAnswers` applies `withSent` with the message as the person sent it, and saves. Today it returns early when there is no note (`:50`), so that path needs it too: without one, `next` gets `e` as it is. The note itself does not change. `keepTyped` is the first thing it does, before `beforeMessage`: text typed less than a second before sending would otherwise be stored after `withSent`, and count as not sent. When Claude was told of questions in the same message, `saveQuestions` writes both, and otherwise `saveAnswers`.
- **Change** `hooks/mod/notes.test.ts`: a message sent, dropped, sent while Claude works, and one from a program; one sent while its answer is still in `typing`; one sent when nothing waits but a closed question with an answer, so without a note; and that no note, no answer of a tool and no text after a compaction holds an answer.
- **Proof:** these tests. Criteria 11, 12 and 18.

### 6. The view

The riskiest step. All it needs is there and tested.

- **Create** `hooks/mod/answering.tsx`:
    - the atom `answering`: `chosen`, `rows`, `visits`, `put` for the lines put last, `isPut`, and `said` for the last result. It is added to `PluginState` in `types.d.ts`;
    - `isInPrompt($)`: whether the strip and the top line say that the answers are in the prompt: `isPut` is set, and `textOf(unsentOf(list))` is still `put`. So a changed answer ends it without more code;
    - `drawQuestions($, elements, options)`: the whole drawing of rules 1 and 2, as `drawList` in `browse.tsx` does for a list. It takes `isFocused`, `isFixed`, `isInline`, `closesOnEscape`, `scrollsFromField`, the rows and columns, the surface, and what opens an item;
    - `startAnswering($)`: sets `rows`, ends `isPut`, and chooses where the keyboard starts (rule 1);
    - `noteTyping($, number, text)`: rule 3's "When it is kept". It keeps the first 8,001 characters, which is enough to be cut later, since an atom has a limit too. When `typing` has another number, `keepTyped` comes first. The one second is a `$.clock.after`, only the last one counts, and it calls `leaveQuestions`;
    - `leaveQuestions($)`: `keepTyped`, then `saveAnswers`;
    - `renewRows($)`: the usual order for `rows`. Beside the chat the view stays open when the keyboard leaves it, and no event of 2.1.299 says so. So `drawQuestions`, when it draws without the keyboard and `rows` is not the order of `questionsToShow`, starts `renewRows` with `$.clock.after(50, ...)`, as the strip does for `meetConversation`. It compares again before it writes, or each drawing would start the next. A variable of the file, set at each drawing as `seat` is in `pane.tsx`, says whether the last drawing had the keyboard. If it had, `renewRows` does nothing, so that no row moves under someone who came back at once;
    - `endPut($)`: sets `isPut` to false, if it is not;
    - `noteField($, element)`: what `ui.focus` tells;
    - `putAnswers($)`: rule 4. It calls `leaveQuestions` first, then `putInPrompt`. `said` gets the result. When the text is in, `put` and `isPut` are set. When Claude Code did not say, only `put` is, since the text may be there. When it was refused, neither changes. It closes the box or the whole window when the text is in.
- **All backgrounds are shown** outside the terminal and where `scrollsFromField` is false. The `read` button is drawn in the second case only.
- **Change** `hooks/mod/pane.tsx`: `place.kind === "questions"` gives `drawQuestions`, as lists have it. The branches for questions, `isShort` and the sentence about typing a number go. `openQuestions` calls `startAnswering` before `openPane`, and `openPane` focuses the field that it names and asks for `ROWS_WANTED`. The command's description becomes "Answer the questions that wait for you, or bring the last session's back". `ui.close` calls `leaveQuestions`.
- **Change** `hooks/mod/browse.tsx`: `followKeyboard` becomes the function that `pane.tsx` calls for a list. **Change** `register.tsx` for that.
- **Change** `hooks/mod/notes.ts`: once a message was not dropped, `noteAnswers` calls `endPut`. `put` is not cleared. `putInPrompt` replaces those lines only where they still stand whole in the box, and a message from a phone leaves the box as it is: with `put` gone, the next 1 would add a second copy.
- **Delete** `questionParts` and `questionsOf`, and with them `hooks/mod/listing.tsx`.
- **Create** `hooks/mod/answering.test.ts`, and **change** `pane.test.ts`, whose tests of the list for reading go or change:
    - the order of the elements stays the same while the agent closes 1.1, closes 2.1, and adds 1.4 and 3.1, and is the usual one after the keyboard has left;
    - typing 36 letters writes no atom but `typing`, and the list once, after a second;
    - Enter, Up, Down, 1, other letters in the top line, and Enter there;
    - the four ways to start: one without an answer, all answered, all sent, no question;
    - refused, unknown, put twice, and an answer changed after it was put;
    - beside the chat: the keyboard leaves, the agent closes 1.1 and adds 1.4, and the drawing has the usual order. The keyboard comes back, and the order is the same. Leaving and coming back within 50 milliseconds moves nothing. A drawing without the keyboard and without a change writes no atom;
    - `isPut` ends with the next message, also with one that answers nothing, and not with a dropped one. After a message from a phone, with the box unchanged, 1 leaves one copy;
    - an answer typed here while another terminal wrote the file last: both answers are in the file and in this terminal's list, and the list's time is the same;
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
| 6, 7         | the newest version, with `/reload-plugins` less than a second after the last key; Escape, `/exit` with `--continue`, a kill and `/clear` with `back` in the old ones too         |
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
