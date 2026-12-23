# Implement round 1

The work is on branch `tcw-272-progress`, in the worktree `.worktrees/tcw-272-progress`. It holds
`tcw-271-questions` up to `010e1ef8a` and `main` up to `a83047e0a`. It is not merged or pushed. This is the first
round, so it answers no rejection. The lead session moves the item by hand, since TCW's own code is under change.

## Open

- **Not tried:** VS Code, the desktop app, a real model, Windows, teammates (agents that stay and exchange messages),
  a computer that sleeps, and a Claude Code folder shared with a container. No program with a window was used for the
  results below.
- **Whether Claude Code's list holds sessions of VS Code and the desktop app** is therefore still open. The guide
  and S-14 in the use cases say so. [How to try it](#how-to-try-vs-code-and-the-desktop-app) is below.
- **One fix is shown by tests only:** with `interface` off, the entry of a session whose screen joins later is
  removed. In Claude Code only those two programs have such sessions.

## What was done, by plan step

- Step 1: **What was still open.** The label goes away at `/clear` without another drawing, in all three versions.
  VS Code and the desktop app were not tried.
- Step 2: **Claude Code's list with states and reasons** (`cf57cfbaa`): `sessions.ts`.
- Step 3: **The shared parts** (`4936aabeb`).
- Step 4: **Reading a shell command** (`1e4df2035`): `commands.ts`.
- Step 5: **The item in hand, its label and the setting** (`188fca0ea`): `hand.ts`, `label.tsx`, `calls.ts`.
- Step 6: **A move that did not happen** (`f4ebbd318`): `moves.ts`.
- Step 7: **The view: this session's item** (`81b378e74`, `66c88cb45`): `progress.tsx`.
- Step 8: **Subagents, and the reading every 10 seconds** (`1c8a9a0df`): `agents.ts`, `watch.ts`.
- Step 9: **This session's entry** (`0687ae4f6`): `entries.ts`.
- Step 10: **Other sessions** (`03837cba8`, `c9a475d76`): `others.ts`.
- **The view with a stranger's eyes** (`2fcde149e`) and **a reading against the spec** (`b86ef8ea3`): below.
- Step 11: **Real sessions:** below. They led to `13fe87049` and `75044621c`.
- Step 12 and 13: **Records and documentation** (`f1650fdb5`): below.
- Step 14: **Breaks on purpose** (`2639911cb`): below.

## Test results

On the final code:

- `python scripts/run_tests.py -j 8`: 11885 passed, 201 skipped in 362 s, exit code 0.
- `python3 scripts/test_mod.py`: validation passed, 804 passed, 0 failed.
- `tcw validate`: 0 errors, 0 warnings. `claude plugin validate`: passed. Prettier: no file to change.

**Breaks on purpose.** About 70 different ones, each in a copy. At first 16 were not noticed:

- 9 would have done harm, and got tests: a refusal that stays after the item was read at another stage, one that
  arrives after `/clear`, an entry that is not written again after a failed write, one written too often, `r` that
  takes an answer that is on its way, a session without an item that can be chosen, the day of an old refusal, "open"
  offered in an item that leads nowhere, and a late list that takes back what was just read.
- 5 showed code that changed nothing, which was removed.
- 2 are still not noticed. One is a condition that only saves a look. The other is that closing the pane ends the
  timer: a test cannot raise that event, and the next reading would end it as well. Real sessions show it.

Beginning work only once a call is over cannot be raised by the mod's tests either. A Python test holds that order in
the source, and a session with the bad order forced showed that it matters.

## Real sessions

Simulated terminals on macOS, a local stand-in for the model, clean settings in a temporary folder, in 2.1.299, 2.1.325
and 2.1.357, the newest installed. Most trials use a stand-in for `tcw` in a Jira project. The view and the moves on
files use this checkout's `tcw`.

| Criterion | Result                                                                                                                                              |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1         | Met: each setting off, also in a running session; `claude -p`; outside a project.                                                                   |
| 2         | Met: each line of it, with the plugin's own skills, also typed.                                                                                     |
| 3         | Met. The label returns after resuming from 2.1.333 on, tried in 12 versions.                                                                        |
| 4         | Met: refused, through `tail -1`, turned down with Escape; the three that work; both backends.                                                       |
| 5         | Met at 80x24 and 160x50, in and out of fullscreen display mode, with the keyboard only. At 40x12 nothing breaks.                                    |
| 6         | Met, also with the `stage-subagent` skill typed by the person.                                                                                      |
| 7         | Met: two checkouts, another project behind `a`, one killed shown within 7 to 11 seconds, and last.                                                  |
| 8         | Met in sessions with times changed by hand: 23 hours, 25 hours, resumed in between. The exact limits with a simulated clock.                        |
| 9         | Met: `/clear`, `/exit`, a terminated and a closed terminal, `/clear` then `/resume`, two terminals.                                                 |
| 10        | Met, in a session and by tests.                                                                                                                     |
| 11        | Met: 10 minutes closed without a call; 10 minutes open with 60 of `claude agents` and none of `tcw`. Once in each version, and again in the newest. |
| 12        | Met with a store's folder that cannot be written.                                                                                                   |
| 13        | Met: all of 2, 4, 5 and 7 in 2.1.299.                                                                                                               |
| 14        | Met: `claude plugin validate` and the Python suite.                                                                                                 |
| 15        | Met: seven at once, with a background session that asks for a permission and `/config` left open, in the right order and words, in all three.       |
| 16        | Withdrawn in the spec.                                                                                                                              |
| 17        | Met: each of the seven failures, and usable again after them.                                                                                       |
| 18, 19    | Met by tests, as the spec plans.                                                                                                                    |

On the final code these were repeated: criteria 2, 3, 4, 6, 9 and 15 in all three versions, and 5 at 80x24 out of
fullscreen display mode. 5 at the other sizes, 8 and 11 ran before the last tests and the last merge, which changed the
text "Esc: close" and removed code that did nothing.

TCW-271's paths still work on the final code: a killed session's questions, `/clear` and two terminals (21 checks, in
2.1.299 and the newest), bringing questions back while the view is open, and closing the pane (4 checks each, in all
three).

## What a stranger could not tell from the view

- Nothing said what the title stood for. It now begins with "Working on:".
- The line of keys was cut at 80 columns in the small box, and offered "open" where nothing can be opened. The second
  was true of a document in TCW-270's pane too, and is corrected there.
- "In hand" says nothing to a person. The view now says how a session gets an item, with a command as the example.
- In the small box an empty row took the place of the first blocker in 2.1.299.

## Faults found after the first build

1. A subagent that moved another item was shown with the stage it had loaded for the first.
2. Before the list of items was read, a shell variable could be shown as a subagent's item.
3. `, not moved` stayed after the item reached another stage in another way.
4. While this project was not known, sessions of all projects stood under "this project", and `a` did nothing.
5. With `interface` off, a session whose screen joins later kept its entry.
6. After `/clear`, a pane beside the chat said only "Nothing to show."
7. "As of" gave no day for an entry that was days old.
8. With no item and a list of items that could not be read, the reason was not shown.
9. Until the first reading, the subagents and sessions were missing without a word.
10. When the person pressed Escape during a `tcw` command, Claude Code stopped the reading of the list with it. A move
    turned down was then sometimes not said, and TCW-270's list said that `tcw` could not be started.
11. The pane said that Ctrl+X, then X closes it from the prompt. It does so only after Ctrl+X, then Tab.

## What the spec or the plan got wrong

- **Spec, rule 2:** the label does not return after resuming in any version before 2.1.333, not only in 2.1.299.
- **Spec, rules 4, 5 and 6** did not name three cases: a refusal that a later stage overtakes, a pane that `/clear`
  empties, and an entry of another day. All four points have a dated line there.
- **Plan:** it did not know that what the mod starts during a call ends with it. It says so now.
- **Plan, step 5:** the listeners for the two skills are in a file of their own, `calls.ts`, and so are those of step 3
  for `tcw` commands. `followChanges` is gone.
- **Plan, step 13:** the guide already said "Three settings", not two, since TCW-271 came first.

## Records and documentation

- Capability `plugin/follow-work-in-progress`, new, Supported. `plugin/turn-the-interface-off` has the fourth setting.
- Taxonomy: the Feature `claude-code-interface` covers the label, the view and the shared entry.
- Guide-Topic-Change: "Following work in progress" in `docs/guide/ai-harness.md`, and the tables there.
- Project-Setup-Change: situation S-14 in `docs/development/use-cases.md`.
- Public-API: a sentence in `README.md`, and the release notes. Any-Code-Change: the changelog.
- The other entries do not fire: no command, configuration key or skill of `tcw` changed.

## How to try VS Code and the desktop app

Somebody who may start them does this, in a TCW project:

1. Open a chat there. Run `/tcw-progress`. The view shows the item, the subagents and the sessions. The desktop app also
   has the label; VS Code has none.
2. In a terminal, with the same Claude Code folder, run `claude agents --json`. It only reads. See whether the
   chat's session ID is in it, and with which `status`.
3. Open `/tcw-progress` in a session in that terminal. If the ID was missing, the chat is called "ended without
   closing". The row must then say "not in Claude Code's list" instead, as the spec's Risks say, which needs one more
   field in an entry.
4. In the chat, turn "TCW inside Claude Code" off. Its row must be gone from the terminal's view.
