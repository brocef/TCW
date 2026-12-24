# Plan — Answer TCW's choices from a list in Claude Code

Rules 1 to 5 and criteria 1 to 11 are those of the spec, and so are the words choice, option and note. "The mod" is the code under `hooks/mod/`. An **atom** is a value that the mod has Claude Code keep for the session. A **listener** is a function that the mod registers with `on(...)` for an event. A **stand-in** is what a test puts in the place of Claude Code or `tcw`. The **final page** is the page after the last item, with the line that takes a 1.

**Start from the branch `tcw-267-plugin-interface` after TCW-281 is merged into it,** in a worktree with its own virtual environment. This plan was written against `fb6ceda40`, before TCW-281's review was answered. If a file named here has changed, read it again before the step. TCW-281's fixes are expected in `answering.tsx`, `kept.ts`, `prompt.ts` and `scripts/test_mod.py`, which this item does not change. One of them matters here: `putInPrompt` ends its text with a line break, so that a second 1 cannot join the last name. If it does not when you start, tell the lead.

Steps 0 to 4 each start with tests that fail for the reason the step gives, and each is one commit. `python scripts/test_mod.py` passes after each, and the mod works. Paths in new tests go through the helpers of `testing.ts`, since the tests also run on Windows. Take the lock first: `lockf -k /tmp/mac-heavy-tests.lock python scripts/test_mod.py`.

## Settled in this plan

- **Three new files.** `choices.ts` holds plain functions that call nothing of Claude Code. `noticing.ts` holds the atom, what notices a choice, and the line at the end of the turn. `choosing.tsx` holds the view. So `calls.ts` needs only `noticing.ts`.
- **The types,** in `types.d.ts`:

    ```ts
    export type ChoiceOption = {
        id: string
        label: string
        description: string
        instruction: string
        /** Whether the project defined it. */
        own: boolean
    }

    /** An item a choice is about: its name as the agent gave it, and its full identifier. */
    export type AskedItem = { given: string; id: string; note: string | null }

    /** A choice as `tcw work choice --json` prints it. */
    export type AskedChoice = {
        choice: string
        question: string
        items: AskedItem[]
        options: ChoiceOption[]
    }

    /** The choice that a person answers in the view, and where they are in it. */
    export type Choosing = {
        shown: AskedChoice | null
        /** The one asked after it, until the person opens it. */
        next: AskedChoice | "unreadable" | null
        /** The ID of the option picked for each item of `shown`, in its order. */
        answers: (string | null)[]
        /** The item on screen, from 0; the number of items for the final page. */
        at: number
        /** Which rows of a list that is too long; null for those that hold the answer. */
        page: number | null
        isExplained: boolean
        /** Goes up with each new list or field, since Claude Code remembers one by its key. */
        visits: number
        /** The lines that were put in the prompt last, and when. */
        put: string
        putAt: number | null
        said: "in" | "refused" | "unknown" | null
        /** Whether an answer was changed or taken away since they were put there. */
        isChanged: boolean
    }
    ```

    `PluginState` gets `choosing: Shaped<Choosing>`, with the shape `choosing-1`. Every write spells `{ lasts: "transcript" }`.

- **A choice that is noticed always goes to `next`,** and only `/tcw-choices` moves it to `shown`. So nobody has to ask whether the pane is open, and the rows on screen cannot change. One exception: when it is exactly the choice in `shown`, `next` becomes null.
- **A limit on length,** `LARGEST_CHOICE = 25_000` characters of JSON and `MOST_ITEMS = 200`. Claude Code 2.1.358 refuses a value of more than 100,000 characters, counting one more for each object, and says nothing. Two choices, the answers and the lines put in the prompt stay below that. A longer one is `"unreadable"`. 40 items with notes of 200 characters and TCW's options take 14,750. The limit counts for each value alone: TCW-271's list has its own.
- **The command has no `immediate`.** Claude Code then holds it until the turn is over. The spec says why. The other commands of the mod keep theirs.
- **No file, and no change of `putInPrompt`, `scripts/test_mod.py`, `tcw/` or `skills/`.** No text for Claude changes.
- **What the mod does not follow:** whether the message was sent. The sentence with the time is true either way, so `prompt.submit` needs nothing.

## The prototype

The whole design was built as a throwaway mod and driven in sessions. It is outside the repository, in the lead session's scratch folder, and the lead gives its path: `v1/hooks/mod/` is the mod, `trial/` holds the programs that drove it, and `out/` what they printed. Take the behaviour from it, and not the code as it stands: it crams its lines, has one test, and differs from this plan here:

| The prototype                                                 | This plan                                          |
| ------------------------------------------------------------- | -------------------------------------------------- |
| keeps all in one file, `choosing.tsx`                         | three files                                        |
| keeps answers by the item's full identifier                   | a list in the order of the items, which is shorter |
| keeps an answer when the item's note has changed              | not then                                           |
| names an item in the label as the agent gave it               | by its key or its short name                       |
| allows 45,000 characters and any number of items              | 25,000 and 200                                     |
| always goes to the first rows of a long list                  | to the rows that hold the answer given before      |
| has no setting, no line with the keys, and no "No answer yet" | has them                                           |
| takes every `{` or `~` for something it cannot read           | only where the shell would change it (step 1)      |
| logs with `$.ui.log(..., { to: "debug" })`                    | the one `$.ui.log` is the line for the person      |
| says that a newer one was asked also when it is the same      | not then                                           |

## What the building changed

Steps 0 to 3 were built on 2026-12-24. Where this section and a step differ, this section holds. "The three versions" are 2.1.299, 2.1.325 and 2.1.358; all of it was seen there unless said otherwise.

**What step 0 had to find out:**

- **Which events tell of a key.** `ui.focus` for Tab, and for Up and Down between fields and buttons. `ui.scroll` for Page Up, Page Down, and Up and Down where they scroll, also with a `Button` that has the keyboard. `ui.input` for each letter and Enter in a field, `ui.press` for a button, and `ui.select` for a row that is picked. The three versions know them all.
- **What tells of no event:** Up and Down inside a `Select`, a letter where nothing takes it, Left and Right, and Page Down in a field before 2.1.337. So in the list of items of `/tcw-work-item`, and later in `/tcw-choices`, moves alone do not hold a question for longer than 1.5 seconds. Enter does.
- **Who has the keyboard:** `$.ui.panes()` says it for the pane (`isFocused`), also after Escape beside the chat and after Ctrl+X, Tab. So nothing has to be followed for it.
- **Two questions at once,** and one of a background subagent, wait side by side, each for its own time. After the first came, the pane does not have the keyboard, so a second command of the same answer was not held again.
- **What the screen shows:** "Waiting…" under the command, as before any question. The mod adds nothing.
- **Escape and Ctrl+C.** Escape leaves the pane, which ends the wait within 0.4 seconds, and a second Escape stops the turn. Ctrl+C stops it at once.
- **Claude Code's own questions,** such as AskUserQuestion, come through `tool.check` too and are held.

**Where step 0 differs:**

- **`noteKey()` takes nothing and only counts.** `holdQuestions` listens for `ui.input`, `ui.press`, `ui.select` and `ui.scroll` of the pane itself, so `answering.tsx`, `browse.tsx` and `choosing.tsx` need no call. Only `ui.focus` stays in `pane.tsx`, since Claude Code refuses a second listener for it.
- **A question without the ID of a call is not held.** Another mod then only asks what would be decided.
- **In auto mode `tool.check` says "ask" of every command that Claude Code then decides by itself.** Each would be held for 1.5 to 8 seconds without any question, one after another. So where the mode is "auto", only that is held which a person is asked: a decision that names a rule, a hook, a plugin or a setting, and the tools AskUserQuestion and ExitPlanMode. 2.1.333 and later tell a mod the mode. 2.1.325 and 2.1.299 do not, and a failure to read it counts as "not known" too.
- **Where the mode is not known, all questions of one turn together are held for no more than 8 seconds,** by the lead's decision, so that the waits of many commands do not add up. A turn is one of the conversation itself (`turn.start` without `agentId`). A subagent's start does not begin the count anew, and its questions count in the turn that runs, or the last one.
- **`classic.PermissionRequest` was tried in place of `tool.check` and is no use,** in the three versions, with a listener that waited 5 seconds. For a command of a background subagent the question came after the wait, and Enter during it ran nothing. For a command of the conversation the question was on screen during the wait with the keyboard, and Enter ran the command. In auto mode, in 2.1.325 and 2.1.358, the event did not come for a command without a rule, but the stand-in for the model cannot decide such a command, so this says little.
- **Not held, by that decision:** in auto mode a question without a rule, a hook, a plugin or a setting, for example when Claude Code cannot decide by itself and asks the person after all.
- **What can still add up:** where the mode is known and is not auto, each command that a `PermissionRequest` hook of the settings allows is held for itself. Seen in 2.1.358: 4 commands of one subagent, with keys that did not stop, took 32 seconds. In 2.1.299 and 2.1.325 the same took 8 seconds in each of two turns.

**Steps 1 to 3:**

- **A word has a doubt and not a yes or no:** "none", "text" when the shell changes what it says, "number" when it may also be several words. The lists are `doubts` beside `words`. Only the words of `tcw` count, not a variable set before it, nor the name of a file after `>`.
- **`withPick(last, value, more)`** takes the page that "More" shows, which `rowsOf` gives as `next`.
- **`labelOf` takes a fourth argument,** whether the note stands above the line already.
- **`isToTell` and `openChoice` are not in step 3 but belong to step 4,** which is the first to use them and can test them. So is the export of `keptChoice`. `noticing.ts` has the atom, `changeChoice`, `noteChoice` and the variable `reading`.
- **`NOTHING_ASKED`** in `choices.ts` is the value before any choice.
- **An option's ID has no limit in TCW.** With 200 items, an ID of more than about 100 characters could make the answers and the message too long to keep, which Claude Code does not say. Nothing is built for it.

**Steps 4 to 8:**

- **A key counts only for what was on screen when it was pressed.** Each pick, press, Enter and 1 carries the `visits` of its drawing, and does nothing when that has changed. So two quick Enters cannot answer an item that the person has not seen.
- **`goToChoice($)`** puts the keyboard in the list after `$.ui.open`. Where the pane beside the chat showed `/tcw-questions`, `/tcw-browse` or the items of `/tcw-work-item`, `autoFocus` alone left the list without it, in the three versions.
- **The final page has its line to type in first where not all fits,** since Claude Code does not bring a line below the edge into view. The rest scrolls below it.
- **Two sentences more than the table has:** with `putAt` set and no answer left, "Put in the prompt at 14:05. You took all answers away since. That text stays there." And after a refusal, the message is shown only while there is one.
- **`rowsOfWords`** in `texts.ts` counts the rows above the list by whole words. `rowsOfText` counts too few, and the last row of the list was then below the edge.
- **`tellOfChoice` says nothing when the conversation has no choice any more,** as after `/clear` in the same turn.
- **The line on a newer choice stands below the list,** so the rows do not move. In six rows it can be out of sight.
- **The new tests were written before the view, and failed** because there was no command, no line and no list. Nine passed before, all for something that does not happen; the rules they hold were broken afterwards, and the round says which breaks were noticed.

**After review round 1.** `review/round-1.md` has the reasons:

- **`opened` compares the whole option that was picked,** as JSON, and no longer its ID alone.
- **`isChanged` in the atom** is set by `withPick` when the answer differs, and by `opened` when an answer is dropped. `putChoice`
  sets it anew when the text is in the prompt, by comparing the message of that moment with the text, so that a change made
  meanwhile counts. The page says "You changed an answer since" only when it is set and the text differs.
- **`holdQuestions` holds in auto mode also a decision that names a `setting`.** That it held nothing in the mode "dontAsk" was wrong,
  as below.
- **`labelOf` gives the short name at most two fifths of the line** where the note or title follows. From 72 columns on that is more
  than the 24 characters that a short name can have. A ticket key is never cut for it.
- **`readQuoted` leaves out a backslash with the line break after it.**

**After review round 2.** `review/round-2.md` has the reasons:

- **`holdQuestions` goes by `approver` in the input of `tool.check`.** Where the mode is known, a call is held only when it
  has an approver, "person" or "host" (`review/round-3.md`), and in auto mode only when `isForPerson` says so too, since there every "ask" has one.
  Where the mode is not known, nothing changes: each "ask" is held, for 8 seconds a turn in all.

## What the builder must know of Claude Code

Tried on 2026-12-24 in 2.1.299, 2.1.325 and 2.1.358 unless said otherwise. TCW-281's plan has more under the same heading.

- **A `Select` is remembered by its key.** With the key it had before, it starts at the row that was picked last. So each visit gets a new key, from `visits`. `value` puts the keyboard on that row, and `autoFocus` gives the new list the keyboard after a pick, also beside the chat.
- **Claude Code writes the chosen row behind the label:** "3 of 12, TCW-40: none ▴". A label that is too long is cut with "…", and so is the word behind it.
- **`e.props.scroll.bodyRows` is right in the first drawing,** and does not depend on what is drawn: 11 above the prompt at 80x24 with `rows: ROWS_WANTED`, 6 in fullscreen display mode at 80x24 before 2.1.334, 23 in the whole window, 44 beside the chat at 160x50.
- **Rows below the edge of the pane are not brought into view** when the keyboard goes there. That is why "More" is needed.
- **A `Button` with the keyboard lets Up, Down, Page Up and Page Down scroll** the pane. Enter presses it.
- **`turn.complete` and `$.ui.log` are known to 2.1.299.** `turn.complete` also comes for a subagent, with `agentId`. The mod has no other listener for it, and a second one without a matcher stops the whole mod from loading.
- **What must outlive a call or a turn starts in `$.clock.after(0, ...)`.** Otherwise Claude Code can stop it, as `calls.ts` says.
- **A drawing may not change an atom.** A key, a command, a listener or `$.clock.after` may.
- **A permission question takes the keyboard from the pane at once,** also one of a subagent in the background after the turn. The next Enter answers it with "Yes", and so does a 1 on the final page. Ctrl+X, Tab does not bring the keyboard back while it waits. `tool.check` tells a mod of the question just before it, but not in a way that keeps the keyboard. A listener there can hold the question back for up to 10 seconds, which step 0 uses.
- **Tests:** one test cannot register the same event twice, also not through `machine`. So new stand-ins go into `testing.ts`. `$.turn.complete(...)` and `ui.select({ key, value })` work in a test (2.1.358).

## Steps

### 0. Hold a permission question back while the person uses the pane

Rule 5 and criterion 11. It comes first, since it also mends the views that exist. A prototype and the programs that showed the fault and the remedy are in the lead session's scratch folder, `build281/permission/`; the lead gives the path.

- **Create** `hooks/mod/holding.ts`: `noteKey($)`, called for each sign of a key in the pane, keeps the time in a variable of the file; `holdQuestions(on)` registers the one listener for `tool.check`. It calls `next(e)` first and gives back that very object. Only when its `decision` is "ask" and the pane has the keyboard does it wait, in steps of 100 ms by `$.clock.sleep`, until 1.5 seconds have passed since the last key and since it began to wait, or 8 seconds in all, or the pane lost the keyboard. Whatever fails while it waits ends the wait, and never the call.
- **Find out first,** in the newest version, 2.1.325 and 2.1.299: which events tell of a key in each view. `ui.focus` comes for moves between fields and rows; letters come through `onInput`. Not known: Up and Down inside a `Select`, and scrolling a document with a `Button` that has the keyboard. Where no event comes, the least wait of 1.5 seconds is all there is, and the round names it. Do not listen for `ui.key`, which 2.1.299 does not know.
- **Also find out:** whether the event names the pane that has the keyboard after a move by Ctrl+X, Tab; whether two questions at once, or one of a subagent, wait together; what Claude Code shows during the wait; and whether Escape or Ctrl+C still stops the turn then. If a wait can block the turn, stop and tell the lead.
- **Change** `pane.tsx` (`followKeyboard`), `answering.tsx`, `browse.tsx` and later `choosing.tsx` to call `noteKey`; `register.tsx` registers `holdQuestions(on)` whenever the mod is on.
- **Create** `hooks/mod/holding.test.ts`, with a clock of its own. All fail since nothing waits: "ask" with keys 0.5 seconds apart comes 1.5 seconds after the last, and after 8 seconds at the latest; "allow" and "deny" at once; nothing held without the keyboard in the pane; the same object is given back, also when the clock throws; leaving the pane ends the wait.
- **Records:** the sentences that TCW-281 put in the guide on this limit change in step 7. The description of the setting `interface` and the capability `plugin/turn-the-interface-off` say that the question waits.
- **Proof:** these tests, and in real sessions criterion 11 for the three views that exist. `/tcw-choices` follows in step 5.

### 1. Read the command

- **Change** `hooks/mod/commands.ts`:
    - `Simple` gets `isKnown: boolean`, false when a word of the program is not certain. In `programsIn` that is: `$` or a backquote outside single quotes that starts a variable, a sum or another command, also inside double quotes; and outside all quotes `*`, `?`, `[`, any other `$`, a `{` that does not stand alone, and a `~` at the start of a word. `readQuoted` therefore gives its text and whether it is certain. `$` before a space or a closing quote is only a sign. It begins as true for each program, also for those inside `$(...)`;
    - new `choiceCommand(text): string[] | "unreadable" | null`: the arguments of `tcw` for the last `tcw … work choice …` in a shell command. Like `stageCommands` it uses `programOf` and the test for the name `tcw`. Options of `tcw` itself, such as `-C`, may stand before `work`. It passes over a command with `-h` or `--help`, and one that is sure to name fewer than two items: all its words are certain, or the only uncertain ones are in double quotes and are one word each. `"${X[@]}"` and `"$@"` may be several, and so may anything uncertain outside quotes. So `readQuoted` also says whether a text may be several words. `"unreadable"`: a word is not certain, a `cd`, `chdir`, `sl`, `pushd`, `popd`, `Set-Location` or `Push-Location` stood before it, or it has `--`, after which `--json` would be taken for an item.
- **Change** `hooks/mod/commands.test.ts`, one test for each line of the table. They fail since `choiceCommand` does not exist; the last two also hold what `stageCommands` gives today, and pass before and after:

    | Command                                                                                                    | Result                                 |
    | ---------------------------------------------------------------------------------------------------------- | -------------------------------------- |
    | plain; `-C ../x`; `/v/bin/tcw`; piped into `tail -1`; `time tcw …`                                         | its arguments, without the pipe        |
    | `'APP-1=It'\''s $5'`, `"APP-2=A note, 5 $"`, 40 items over 40 lines, `APP-1=two\ words`                    | its arguments, the notes as written    |
    | two choices in one line                                                                                    | the last                               |
    | `{ tcw work choice pick-items APP-1 APP-2; }`                                                              | its arguments                          |
    | among two items or more: `$ITEMS`, `"$ITEMS"`, `"APP-1=$(date)"`, a backquote, `APP-*`, `APP-{1,2}`, `~/x` | `"unreadable"`                         |
    | `cd sub && tcw …`; `pushd`; `-- APP-1 APP-2`; a PowerShell line that goes on with a backquote              | `"unreadable"`                         |
    | `run-stages "$ITEM"`; `pick-items "APP-1=$(date)"`                                                         | null: one item                         |
    | `pick-items "$@"`; `pick-items "${X[@]}"`; `pick-items $ITEM`                                              | `"unreadable"`                         |
    | one item; no item; `--help`; `echo "tcw work choice …"`; the words in a heredoc or a comment               | null                                   |
    | `APP_X=$HOME; tcw work choice pick-items APP-1 APP-2`                                                      | its arguments: another program's words |
    | `cd $X && tcw work advance APP-1`; `tcw work stage prompt spec "$ITEM"`                                    | `stageCommands` as before              |

- **Proof:** these tests. The reading part of criterion 4.

### 2. The choice, as plain functions, and the run of `tcw`

- **Change** `hooks/mod/types.d.ts`: the types above.
- **Change** `hooks/mod/tcw.ts`: `readChoice($, args, cwd): Promise<Answer<AskedChoice>>` runs `tcw` with `args` and `--json` at the end. `askTcw` and `runTcw` get an optional last argument, the folder, which is `$.session.root()` when left out. Its form is checked as `readTerms` does: `items` and `options` must be lists, or the answer is `TOO_OLD`. `own` counts only when it is `true`.
- **Create** `hooks/mod/choices.ts`:
    - `isTooLong(choice)`: more than `MOST_ITEMS`, or `LARGEST_CHOICE` characters, counting one more for each item and option;
    - `isSameChoice(one, other)`: the same name, and the same items by full identifier in any order;
    - `opened(last: Choosing): Choosing`: what `/tcw-choices` makes of the atom. With a choice in `next` it takes that. When `isSameChoice`, an answer stays with its item if the item's note and the whole option that was picked are the same as before; `put` and `putAt` stay, and `at` is the first item without an answer, or the final page. Without a choice in `next`, `at` stays as it is. For another choice all begins anew, but `visits` goes on. In every case `page` is null, `isExplained` false, `said` null, and `visits` one more. With `"unreadable"` nothing else changes;
    - `withPick(last, value)`: what a row does: an option's ID, or one of the constants `LATER`, `EXPLAIN`, `BACK`, `MORE`. They start with `/`, which no option's ID can;
    - `rowsOf(choosing, room)`: the rows for the item on screen, each `{ value, label }`, and `pages`. All when they fit in `room` less one for the label, else `room - 2` of them and "More". With `page` null, the page is the one that holds the answer given;
    - `itemName(list, item)`: the ticket key by `itemNamed`, or `given`, through `clean`. It is for the message, the final page and the text above the list;
    - `labelOf(list, choosing, columns)`: the line of rule 2. An item without a key is named by `shortName` of `texts.ts`, which drops folder and date. It is cut with `cutTo` so that 12 columns stay free for the answer that Claude Code writes behind it;
    - `messageOf(list, choosing)`: rule 3's text, or "" when no item has an answer. An option's label goes through `clean` too, since a project wrote it.
- **Change** `hooks/mod/testing.ts`: `dirs`, the folder of each run of `tcw`, beside `runs`. **Change** `testing-view.ts`: `all.choice`, what `tcw work choice` answers, also when `-C <folder>` stands before it: `viewing` looks at `args[0]`. Without it that verb would get the answer for `documents`. `testing.ts` gets `CHOICE`, a choice as `tcw` prints it, with `keep` as the project's own.
- **Create** `hooks/mod/choices.test.ts`; **change** `tcw.test.ts` for `readChoice`: the arguments, the folder, an answer without `options`, and exit codes 2 and 4. Each of these fails without its rule:
    - the text of rule 3, for keys and for names as given; "discard it" with a note that begins with "Discard:", not with "Tag: Discard:", not for another option, and not when `recommend` is the project's own; no title and no note in it (criterion 9);
    - the same choice again keeps its answers, also with its items in another order; one with a new note, or whose option is gone or says something else, is null, and the list opens at the first item without an answer, wherever it stands now; another choice begins anew;
    - `labelOf` with three items whose identifiers have 60 characters and more and differ only at the end, at 80 columns: the place, a short name, and the start of the note;
    - `rowsOf` with 7 rows in rooms of 6, 7, 8 and 11; with 13 rows in 6, where walking through "More" meets each row once; an answer on the third page; no "Go back" at the first item;
    - 200 items and 201; 25,000 characters and one more. With 200 items, both choices at the limit, all answered, all of the atom has fewer than 99,000 characters.
- **Proof:** these tests. Criteria 1 and 9, and the plain part of 4 and 5.

### 3. Notice a choice and keep it

- **Create** `hooks/mod/noticing.ts`:
    - the atom `choosing`, `keptChoice($)` and `changeChoice($, change)`;
    - `noteChoice($, command, cwd)`: `choiceCommand`, then `readChoice`, one after another, so that an earlier command cannot come last. Nothing waits for it but `reading`, below. When `tcw` ran and failed (`exitCode` is a number), the last choice stays. When it could not be run or its answer not read, or `isTooLong`, it is `"unreadable"`. Fewer than two items or no option changes nothing. The session's ID is asked before and after, and nothing is written when `/clear` came meanwhile;
    - `isToTell`, a variable of the file: whether the choice noticed last can be shown. An unreadable one after it unsets it;
    - `openChoice($): Promise<string | null>`: waits for the reads under way, writes `opened(...)`, and gives the sentence for no choice ("Claude has asked no choice about several items in this conversation.") or for an unreadable one, else null.
- **Change** `hooks/mod/calls.ts`: `followCommands(on, hasProgress, hasChoices)`. Only for a command that holds the word `choice`, with `hasChoices`, in the main conversation and in a TCW project, it asks `$.session.cwd()` before `next(e)`. In `goOn`, and only when the result has no `deny` and no `isError`, it calls `noteChoice`.
- **Change** `hooks/mod/register.tsx`: `hasChoices = isOn && options.choices !== false`, passed on.
- **Change** `testing.ts`: `choosing` in `KEPT` and in what `give` takes, and `choiceNow()`, what the mod kept last. `mock.clock` and `/clear` are there.
- **Create** `hooks/mod/noticing.test.ts`. The tests fail since nothing is kept:
    - each form of criterion 4 through `run`, with the run of `tcw` and its folder, also after `shell.cwd` changed; those that must leave the last choice alone: from a subagent (`agentId`), a result with `isError`, a denied call, exit code 4, one item, no options;
    - a run that is too slow, one that prints no JSON, and one too long: `"unreadable"`;
    - two commands of which the first is answered last; `/clear` during the read;
    - a second choice leaves `shown` as it was, and the same one again leaves `next` null;
    - with `choices` off, and outside a TCW project: no second run. This passes before the step. Break it on purpose to see it fail.
- **Change** `tests/test_plugin_manifests.py`: `test_what_outlives_a_shell_command_begins_after_it` names `noteChoice($` too. It fails until `goOn` calls it.
- **Proof:** these tests. Criteria 2 and 4, and the runs of 3. Nothing is shown yet.

### 4. The view, the command, the line and the setting

The riskiest step. All it needs is there and tested. The parts are one commit: the line names the command, and the command opens the view.

- **Create** `hooks/mod/choosing.tsx` with `drawChoice($, elements, frame)`, which takes `isFocused`, `isFixed`, `closesOnEscape`, `close`, `columns` and `rows`, and draws one of:
    - **an item:** the `Select` with the key `item <at>#<visits>`, `autoFocus`, the label by `labelOf`, the rows of `rowsOf` and `value`. The question, the item with its title, and the note stand above it when all of that and the list fit in `rows`; `rowsOfText` counts them. With another row left, below it: "Up, Down: choose · Enter: answer · Esc: close, answers are kept", and beside the chat "Esc: the prompt" for its end;
    - **the options' meaning:** a `Button` with the key `leave <visits>`, `hotkey="b"` and `autoFocus`, then each option. Text of a project goes through `clean` and is drawn with `Text`, not as Markdown, so that it cannot look like the pane's own;
    - **the final page:** the question, the counts, the sentence on what became of the text, for `refused` the message itself, and an `Input` with the key `put#<visits>`, `autoFocus` and `submitLabel="back"`. `onInput` calls `putChoice` when the text ends with 1 and there is an answer. `onSubmit` goes to the last item;
    - **on each:** `withoutKeyboard` when it has no keyboard, but not on the final page while `put` equals the text: it tells the person to empty the prompt, which then holds their answers. `answering.tsx` leaves it out in the same case. And the line on a newer choice when `next` is not null: for `"unreadable"`, the sentence that it cannot be shown here.
- **In the same file** `putChoice($, close)`: `messageOf`, then `putInPrompt($, text, put)`, then `said`; `put` unless it was refused; `putAt` the time when it is in, and null when `unknown`; and `visits`. It closes the pane where that covers the prompt. As `putAnswers` in `answering.tsx`, it does nothing while one is under way. The sentences:

    | `said`                                              | Sentence                                                                             |
    | --------------------------------------------------- | ------------------------------------------------------------------------------------ |
    | `refused`                                           | Claude Code did not take them now. Press 1 to try again, or type this in the prompt: |
    | `unknown`                                           | Claude Code did not say whether it took them. Look in the prompt first.              |
    | else, with `putAt` set, and no answer changed since | Put in the prompt at 14:05. If it is still there, Enter sends it.                    |
    | else, with `putAt` set                              | Put in the prompt at 14:05. You changed an answer since. 1 puts the new text there.  |
    | no answer                                           | (the line to type in says "No answer yet")                                           |

- **Change** `hooks/mod/noticing.ts`: `tellOfChoice(on)`, the one listener for `turn.complete`. It calls `next(e)` first. For the main conversation it starts, with `$.clock.after(0, ...)`, a function that waits for `reading`, and when `isToTell` is set, unsets it and calls `$.ui.log("To answer from a list, type /tcw-choices")`. So a slow `tcw` does not hold up the end of the turn.
- **Change** `hooks/mod/pane.tsx`: `addChoicesCommand`, without `immediate`, described as "Answer what Claude asked about several items, from a list"; `openChoices(on)`, as `openQuestions`, with the text of `openChoice` when there is one; `place.kind === "choice"` in the drawing; `ROWS_WANTED` also for it; `closeOn` takes `"choice"`.
- **Change** `types.d.ts`: `{ kind: "choice" }` in `Place`. **Change** `texts.ts`: `OwnPlace` leaves it out too.
- **Change** `hooks/mod/register.tsx`: with `hasChoices`, `tellOfChoice(on)`, `openChoices(on)` and `addChoicesCommand`; without it `closeOn($, "choice")`.
- **Change** `.claude-plugin/plugin.json`: the setting `choices`, title "List for choices", on by default: "When Claude asks you a TCW choice about two or more work items, answer it from a list with /tcw-choices. A line in the chat says so. TCW then runs `tcw work choice` a second time, and keeps the choice and your answers with the conversation. Off: you answer in the chat." **Change** `tests/test_plugin_manifests.py`: `choices` in `test_the_mods_settings_are_on_by_default`, and a test that the description names the command and the second run. Both fail first.
- **Change** `testing.ts`: a stand-in for `ui.log` with `said`, the lines for the transcript. `testing-view.ts`: one for `turn.complete`, `endTurn($, more)`, and `pick($, value)`, which picks a row of the list on screen.
- **Create** `hooks/mod/choosing.test.ts`; **change** `register.test.ts` for the settings. All fail since the command does not exist:
    - the line: once at the end of the turn, not at a subagent's end, not without a choice, not for `[]`, not a second time at the next turn, and after a `tcw` that is slower than the turn;
    - from the first item to the message in `box.text`, with going back, a changed answer and "No answer now", and the label at each;
    - at 6, 11 and 22 rows: what stands above the list; every row reached with "More"; the list starts at the answer, also when it is on a later page;
    - the list of the project's own marks exactly `keep`; the meaning shows its whole instruction and no other's; `b` and Enter return;
    - 40 times Enter from the first of 12 items leaves `box.fills` at 0. So does 1 without any answer;
    - each row of the table of sentences, and after `unknown` and opening again, none with a time; 1 twice leaves one copy, and a "1" typed behind the text after the fill leaves the last name whole;
    - beside the chat after 1: no line that says to empty the prompt; a newer choice that cannot be shown: the pane says so; a changed answer takes the place of the text before; text before it stays;
    - `box.refusal`: the box is unchanged and the message is on screen (criterion 7);
    - closing and `/tcw-choices` again: the same item. A newer choice while the pane is open: the same rows and one line more. `/tcw-choices` then shows it;
    - `/clear`; the three sentences of the command without a list;
    - TCW-271's list is the same object before and after;
    - `registered` holds the command without `immediate`; with `choices` off, `interface` off, and outside a project there is no command, and `/tcw-work-item` is there with `choices` off. Turned off while the pane shows the list, the pane closes;
    - a title and a note with marker words: not in `box.text`.
- **Proof:** these tests, and `claude plugin validate` in `scripts/test_mod.py`, which lists `$.prompt.fill (via putInPrompt)` alone. Criteria 1 to 3 and 5 to 10, as far as a test can show them.

### 5. Real sessions

In simulated terminals, with clean settings and a stand-in for the model. Take the programs of the trial and point them at the new code. The project and the `tcw` that they use are in `setup/` beside `trial/`. The lead gives the folder of the older versions of Claude Code, whose path is in `trial/c.py`. No window of any program is opened. Record each command and what the screen showed. "Old" is 2.1.299 and 2.1.325.

| Criteria | What to run                                                                                                                                                                                                                                                       | Program             |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------- |
| 1, 5, 6  | newest, old and 2.1.337 at 80x24 in both display modes and at 160x50 in fullscreen display mode; the newest at 160x50 in the default one                                                                                                                          | `flow.py`, `all.sh` |
| 4        | newest, old; add the command run by a subagent                                                                                                                                                                                                                    | `hear.py`           |
| 5        | a project with ten long options, at 80x24, in newest and old                                                                                                                                                                                                      | `many.py`           |
| 5        | one item without an answer, an answer taken away again; the model does not get the dim line                                                                                                                                                                       | `none.py`           |
| 7        | beside the chat with text in the prompt; a newer choice while the pane is open; the same again                                                                                                                                                                    | `rest.py`           |
| 7        | the command typed while Claude works, with a permission question in that turn: the list opens only after the turn. In 2.1.299, 2.1.325 and the newest                                                                                                             | `queued.py`         |
| 7        | a background subagent asks for a permission while the list is open, then Enter, and 1 on the final page (`KEY=enter`, `KEY=1`): what each answers, whether the command ran, and that the answers given before are still there. In 2.1.299, 2.1.325 and the newest | `back.py`           |
| 8        | `/exit`, a kill, `/compact`, `/clear` and `/resume`, in the newest, 2.1.333 and old; TCW-271's list near its limit beside it                                                                                                                                      | `keep.py`, `big.py` |
| 3        | `choices` off, `interface` off, `claude -p`, and a folder outside TCW: no line, no command, and one `tcw work choice` in the log of a `tcw` that writes down its runs                                                                                             | new                 |
| 1, 5     | a project with ticket keys, through a small `tcw` that prints a list with keys and hands `work choice` on: keys in the line, on the final page and in the message                                                                                                 | new                 |
| 5        | three items without keys, named by full identifiers of 60 characters or more that differ at the end, at 80x24, in newest and old: the line above the list tells them apart by note or title                                                                       | new                 |
| 6        | 1 twice, 0.05, 0.15 and 0.3 seconds apart, and held for a second, in the box and beside the chat, in newest and old: the message is whole, nothing is sent                                                                                                        | new                 |
| 4        | a choice answered in part, then asked again with one note changed: that item has no answer and the list opens there                                                                                                                                               | new                 |
| others   | `/tcw-work-item`, `/tcw-questions`, `/tcw-progress` and `/tcw-browse` once each, since `pane.tsx` and `calls.ts` changed                                                                                                                                          | those of TCW-281    |

- **Traps of the programs:** start with `--permission-mode default`, since without it a session begins in auto mode, which cannot work with the stand-in. A command with `export` or a variable brings a permission question, which must be answered before `/tcw-choices` is typed. In fullscreen display mode an earlier answer of the command is still on screen, so look for the last match.
- **Not run:** VS Code and the desktop app. They open windows, so nobody runs them without the user's yes to the lead. Windows gets the mod's tests only.
- **When a session shows a fault,** first add a test that fails, then the fix, as a commit of its own.

### 6. Records

- With the `capabilities-create` skill: add `plugin/answer-a-choice`, with the Feature `claude-code-interface` and the Subject `tcw.taxonomy/choice`. It says what a person does, that nothing is sent for them, that they can read what an option does first, and what is kept. It links `work/ask-a-choice`. In `plugin/turn-the-interface-off`: the fifth setting, and "All four are on" becomes "All five".
- With the `taxonomy-create` skill: the Feature `claude-code-interface` also covers answering a choice, and its `vocabulary` gets `tcw.taxonomy/choice`.
- **Proof:** `tcw validate`, and the records match `capabilities.yaml`.

### 7. Documentation Sync

The entries of `tcw work docs` that fire, through the `documentation-sync` skill:

- **Guide-Topic-Change**, `docs/guide/ai-harness.md`: a new section "Answering a choice about several items" after "Claude's open questions in view", with its line in the list of contents. It says: when the line comes, and that the list never opens by itself; the rows, "More" and "What these options mean"; what "(this project's)" means; that 1 puts the message in the prompt, that the mod reads the prompt box then, and that Enter there sends it; that `/tcw-choices` waits while Claude works, so that a key for the list does not answer a permission question; as a limit, that a subagent in the background can still ask while the list is open, and that Enter or 1 then answers its question with "Yes", so look before you press while subagents run; when a choice cannot be shown; what is kept, and that it does not come back after resuming before 2.1.333; that TCW runs `tcw work choice` a second time. "Four settings" becomes "Five settings", with a row for "List for choices"; "four options are not yet set" becomes "five"; the table of harnesses gets a row. **Change** `docs/guide/configuration.md`, "Choices": one sentence with a link to that section.
- **Change** `tests/test_plugin_manifests.py`: a test like `test_the_guide_says_what_the_question_list_adds` for the facts above, and "Five settings" where a test asks for "Four settings". Both fail first.
- **Public-API**: `README.md`, one sentence with a link beside those on `/tcw-browse` and `/tcw-progress`; and one file in `docs/release-notes/upcoming/`, named by this item's folder. **Any-Code-Change**: one in `docs/changelogs/upcoming/`. Those of TCW-273 and TCW-281 stay as they are.
- **Not expected to fire:** Contributor-Workflow-Change, Documentation-Layout-Change, Jira-Change, Skill-Driven-Component and Configuration-Key-Change (`choices` is a setting of the plugin, and no key of TCW's), Project-Setup-Change, and `examples/`.
- **Proof:** the tests named here, `tests/test_documentation_layout.py`, and the check of the formatting.

### 8. The implement round

- Take the lock and run `python scripts/run_tests.py -j 8` in the background, then `python scripts/test_mod.py`, `tcw validate` and the check of the formatting.
- Break each rule on purpose in a copy, one at a time, and see a test fail. Name each break that no test notices.
- Write `implement/round-1.md`: the results, each criterion with how it was seen, what the spec and this plan got wrong, the limits below, and what was not tried.

## Limits to name in the round

- Those that the spec's rule 1 lists under "Limits of noticing and reading".
- The limits of holding a question back that the spec's rule 5 lists under "What remains".
- A permission question that comes after a pause of 1.5 seconds, or after 8 seconds of keys, takes the keyboard from the pane. An Enter or a 1 pressed just then answers it with "Yes". With `/tcw-choices` only a subagent in the background can cause that.
- Before 2.1.333 the choice and its answers are gone after resuming. The agent can ask again.
- `tcw` is the first one on the `PATH` of Claude Code. A variable set in the command line, such as `TCW_PROJECT_X=… tcw work choice …`, is not passed on to the second run.
- In PowerShell an apostrophe written `''` is left out of a note on screen.
- A choice asked through another program, such as `uv run tcw`, `timeout 30 tcw`, `python -m tcw`, `env -C x tcw` or `bash -lc '…'`, is not noticed. An earlier one is then still offered.
- Items without a ticket key whose names share their first 24 characters look alike in the line above the list. The number, the note or the title tells them apart.
- After "No answer now" on the last item, Enter on the final page goes back to it, and one more Enter picks its first option. The counts on the final page show it.
- An answer to a choice that was replaced by another one is gone, unless its message was put in the prompt.
- With one conversation open in two terminals, each has its own answers.

## Verification

What no test can show is in step 5, and the round records each as seen or not seen: where the keyboard is after each pick, which rows are in sight, what Enter held down does, what comes back after resuming, and what the model gets. Not planned: a real model, the desktop app, VS Code, mouse clicks on a row, a text that Claude Code refuses in a session, and views in a live session on Windows. The user tries everything together once all items of TCW-267 are built.

### Every criterion and its step

| Criterion | 1       | 2    | 3       | 4       | 5       | 6    | 7    | 8       | 9    | 10  |
| --------- | ------- | ---- | ------- | ------- | ------- | ---- | ---- | ------- | ---- | --- |
| Step      | 2, 4, 5 | 3, 4 | 3, 4, 5 | 1, 3, 5 | 2, 4, 5 | 4, 5 | 4, 5 | 3, 4, 5 | 2, 4 | 4   |

Criterion 11: steps 0 and 5.
