# Implement round 3

This round answers `review/round-2.md`, which rejected round 2. The work is on branch `tcw-282-choices`, in the worktree `.worktrees/tcw-282-choices`. Nothing is merged or pushed, the item was not moved, and nothing was written to its ticket. "Newest" is Claude Code 2.1.358.

## The points of the review

1. **The question of a subagent with a permission mode of its own, in a session in "dontAsk": mended.** `holdQuestions` in `hooks/mod/holding.ts` no longer goes by the session's mode "dontAsk". Where the mode is known, it holds a call only when `approver` in the input of `tool.check` is "person". In auto mode `isForPerson` must agree too, as before, since there the approver is "person" for every "ask".
2. **A subagent in "dontAsk" in a session in "default" waited for nothing: mended,** by the same condition. Every version tried that tells the mode names the approver for each question that a person got, so no version needs an exception.
3. **The sentences on "dontAsk": corrected** in the spec (rule 5 and the dated note), the plan, the guide, the changelog and the names of the tests. The two earlier rounds stay as they were written. The capabilities say nothing on it that is wrong, so no record changed.
4. **Small: done.** A test holds that a backslash before a carriage return and a line break stays. The spec's rarer differences name a variable whose name follows `$`, a backslash and a line break inside double quotes.

Where the mode is not known, nothing changed: each "ask" is held, for 8 seconds a turn in all.

## What Claude Code says of the approver

Logged in sessions with a mod that held nothing, before the change. "The three questions" are one for a Bash command, AskUserQuestion, and ExitPlanMode in the mode "plan", all by the conversation.

| Version            | Tells the mode | The three questions | Bash by a subagent, all in "default" | Bash by a subagent in "default", session in "dontAsk" | Bash by a subagent in "dontAsk", session in "default" |
| ------------------ | -------------- | ------------------- | ------------------------------------ | ----------------------------------------------------- | ----------------------------------------------------- |
| 2.1.325            | no             | "person"            | not tried                            | not tried                                             | not tried                                             |
| 2.1.328            | no             | "person"            | "person"                             | "person"                                              | absent, nobody asked                                  |
| 2.1.330, 2.1.332   | no             | "person"            | "person"                             | not tried                                             | not tried                                             |
| 2.1.333, 2.1.337   | yes            | "person"            | "person"                             | "person"                                              | absent, nobody asked                                  |
| 2.1.334 to 2.1.336 | yes            | "person"            | "person"                             | not tried                                             | not tried                                             |
| 2.1.353 to 2.1.357 | yes            | "person"            | not tried                            | "person"                                              | absent, nobody asked                                  |
| 2.1.358            | yes            | "person"            | "person"                             | "person"                                              | absent, nobody asked                                  |

- **More, in 2.1.328, 2.1.333, 2.1.337 and 2.1.358:** AskUserQuestion in "acceptEdits", "auto" and "bypassPermissions", and a Bash command that a rule asks about in "bypassPermissions", were asked, with the approver "person". In "dontAsk" AskUserQuestion and such a command were refused without a question, with no approver.
- **A subagent's own questions:** it has no AskUserQuestion in the versions tried. ExitPlanMode by a subagent in "plan" was asked in 2.1.328 to 2.1.337, with the approver "person". In 2.1.358 that call did not reach `tool.check`, and nobody was asked.
- **In a session in auto mode** the check of auto mode also applied to a command of a subagent whose definition says "default" (2.1.333 and 2.1.337). So the condition for auto mode is right for subagents too.

## Test results

On `e38a181b2`, the last commit before this round, which adds only this file:

- `python scripts/test_mod.py`: validation passed, 1423 tests passed, exit code 0. Before the documents were changed, the same tests also passed with 2.1.356, which CI uses.
- `python scripts/run_tests.py -j 4`: 11927 passed, 201 skipped in 418 s, exit code 0.
- `tcw validate`: 0 errors, 0 warnings, exit code 0.
- Prettier on each changed file that is not Python: no difference.

**The tests came first.** Five tests of the mod failed before the change: one for a person who can answer in "dontAsk", and four for calls that nobody can answer, in "default", "acceptEdits", "plan" and "auto". The changed test of the guide failed against the guide of before. The test for the carriage return passed at once, as the code was right already.

**Breaks on purpose:** 5, one at a time, and tests noticed each: the approver ignored (5 failed), nothing held in a session in "dontAsk" (1), an unknown mode treated like a known one (19), auto mode by the approver alone (1), and the backslash before a carriage return taken away (1).

## Real sessions

Simulated terminals on macOS with a local stand-in for the model and clean settings, 160x50, `/tcw-browse` beside the chat, Page Down every 0.3 seconds, or 0.4 in the second row. The mod's code in them is that of `e38a181b2`.

| Version | Session, and who calls                                              | What was seen                                                      |
| ------- | ------------------------------------------------------------------- | ------------------------------------------------------------------ |
| newest  | "dontAsk", a subagent in "default"                                  | asked after 8.2 seconds; the command ran only after the answer     |
| newest  | "dontAsk", the conversation, three commands and one AskUserQuestion | refused with no wait                                               |
| newest  | "default", a subagent in "dontAsk"                                  | refused with no wait                                               |
| newest  | "default", a subagent in "default"                                  | asked after 8.1 seconds                                            |
| newest  | "default", the conversation: a command, and AskUserQuestion         | asked after 8.1 seconds, each                                      |
| newest  | "plan", ExitPlanMode                                                | asked after 8.2 seconds                                            |
| newest  | auto mode: AskUserQuestion, and a `cat` that a setting asks about   | asked after 8.2 and 8.3 seconds                                    |
| newest  | "default", a subagent in auto mode                                  | asked after 8.3 seconds, since the stand-in cannot do auto's check |
| 2.1.333 | "dontAsk", a subagent in "default"; "default", AskUserQuestion      | asked after 1.6 and 1.8 seconds                                    |
| 2.1.333 | "default", a subagent in "dontAsk"                                  | refused with no wait                                               |

In 2.1.333 the wait is short because Page Down in a field tells the mod nothing before 2.1.337, as the plan says.

## What the spec and the plan got wrong

- Rule 5 and the plan took the session's mode for the mode of every call. Both have a dated correction.
- The spec and the guide named 2.1.299 and 2.1.325 as the versions that do not tell the mode. 2.1.328, 2.1.330 and 2.1.332 do not either, and 2.1.333 is the first that does. The guide says "before 2.1.333" now.

## Documentation

Changed: `docs/guide/ai-harness.md`, this item's file for the changelog, the spec, the plan, and `tests/test_plugin_manifests.py`, which asks the guide for the new facts. The release note stays: no sentence in it is wrong. No other entry of `tcw work docs` fired.

## Limits

Those of the earlier rounds hold, apart from the two that this round mends. New in the spec, and the first also in the guide:

- **A subagent in auto mode, in a session in another mode:** each of its commands can be held for up to 8 seconds although Claude Code may settle it by itself. Its approver is "person", and a mod can read only the session's mode. The code before this round did the same.
- **The mode "plan" where Claude Code uses the check of auto mode:** the same. Seen in the log only, for the start of a subagent in 2.1.358.

## Not tried

- 2.1.326, 2.1.327, 2.1.329, 2.1.331 and 2.1.338 to 2.1.352, which are not on this computer.
- The fixed code in sessions in other versions than 2.1.333 and 2.1.358.
- A subagent in "default" or "dontAsk" in a session in auto mode in 2.1.358: the stand-in did not get as far as its command.
- A real model, the desktop app, VS Code, Windows, Linux and the mouse.
