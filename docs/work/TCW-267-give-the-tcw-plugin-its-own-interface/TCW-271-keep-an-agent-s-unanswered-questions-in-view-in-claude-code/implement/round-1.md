# Implement round 1

The work is on branch `tcw-271-questions`, in the worktree `.worktrees/tcw-271-questions`. It
is not merged or pushed. This is the first round, so it answers no rejection.

## Open

- **Criterion 16 is not met yet.** Nothing has been measured. `evals/prose_questions.py` is
  ready for it, and the lead session does it. The round is not to be accepted before that.
- **Not tried at all:** a real model with the final wording of the tools and the section, the
  desktop app, VS Code, Windows, and teammates in terminal windows of their own.

## What was done, by plan step

- Step 1: **What each Claude Code version does:** the table below. The spec was corrected where the
  plan found it wrong (`50f09b6f2`), and names the versions (`dca4b949c`).
- Step 2: **The list and its numbers** (`aecbe88b3`): `numbers.ts` and `questions.ts`.
- Step 3: **The two tools and the setting** (`db4940ada`): `guidance.ts` and `asking.ts`. A fault
  found by breaking the code on purpose: two agents asking at once could save the lower
  count last (`711c9838d`).
- Step 4 and 5: **The note, and the message after compaction** (`35abb005e`): `notes.ts`. One commit
  for both steps, not two as planned, since they share a file and its tests.
- Step 6: **The strip** (`bbe6f1f48`): `strip.tsx`.
- Step 7: **The command and the pane** (`08db0450c`).
- Step 8: **The script for the measurement** (`6213b91d5`, `9780546c5`).
- Step 9: **Real sessions:** below. They led to two fixes: at 40 columns the first row cut the last
  letters of the command (`d7de91d1d`), and TCW-270's pane said that Ctrl+X then X closes it
  when the keyboard is elsewhere, which it does not (`15d911c2f`).
- Step 10: **Records** (`3d6cd1de2`): the term `open-question`, the capability
  `plugin/keep-open-questions-in-view`, Supported, and changes to `claude-code-interface` and
  `plugin/turn-the-interface-off`.
- Step 11: **Documentation** (`b8f68ad65`): below.

## Test results

- `python scripts/run_tests.py -j 8` on the final code: 11713 passed, 201 skipped in 288 s.
  An earlier run had one failure: `tests/test_object_folder_sweep.py` wants every listing of a
  folder in `evals/` named with its reason, and the new script's was not.
- `python3 scripts/test_mod.py`: validation passed, 323 passed, 0 failed.
- `tcw validate`: 0 errors. Prettier: no file to change.
- `tests/test_prose_questions.py` and `tests/test_plugin_manifests.py` on Python 3.11: passed.

Tests were written first and seen to fail, except the strip's, which were written with its code.
About 30 breaks were made on purpose. Three were not noticed at first and got tests. Two more are
not noticed because another line does the same.

## What each Claude Code version does

Seen with a throwaway mod and a stand-in for the model.

| What                                                     | 2.1.299          | 2.1.325          | 2.1.356 |
| -------------------------------------------------------- | ---------------- | ---------------- | ------- |
| Tools registered, answered at `tool.call`, agents named  | yes              | yes              | yes     |
| The section, and telling a teammate apart                | yes              | yes              | yes     |
| The note, idle and during a turn                         | yes              | yes              | yes     |
| `$.store`, the strip's limits, hearing the pane close    | yes              | yes              | yes     |
| The list after `--continue` and `/resume`                | **no**           | **no**           | yes     |
| The list as it was, after going back in the conversation | **no**           | **no**           | yes     |
| The message after `/compact`                             | **no**           | **no**           | yes     |
| The message after a compaction in the middle of a turn   | one request late | one request late | yes     |

- **The list on resuming** was also lost in 2.1.314, 2.1.328, 2.1.330 and 2.1.332, and kept in
  2.1.333, 2.1.334, 2.1.336 and 2.1.337.
- **The message after `/compact`** was also lost in 2.1.314, and arrived in 2.1.328, 2.1.333
  and 2.1.337.
- **A delay would work, and was left out by decision.** Added 0.3 seconds after the compaction,
  the message arrived in all seven versions tried, 2.1.299 included. It was not built because
  those versions are superseded, the list stays on screen, and the note and both tools still
  give the agent the numbers.

## Criteria

"Real" is a session of the finished mod in a simulated terminal, with a stand-in for the model
and for `tcw`: in all three versions, or in 2.1.356 where marked "newest". The sessions for 1, 2,
5, 8 and 13 ran before the two small fixes of step 9, which touch only a row's text and a hint.

| #   | Holds | How it was seen                                                                                  |
| --- | ----- | ------------------------------------------------------------------------------------------------ |
| 1   | yes   | Real, newest, each of the four cases; and tests                                                  |
| 2   | yes   | Real, newest: three modes, "ask" rules, a deny rule for each tool                                |
| 3   | yes   | Real: compaction, going back, and going back then restarting. Tests for the rest                 |
| 4   | yes   | Real: six numbers, names, `asked_by`, an agent without the tools, a teammate                     |
| 5   | yes   | Real: one note, idle and during a turn. Tests for each example text                              |
| 6   | yes   | Tests                                                                                            |
| 7   | yes   | Real: every size, in and out of fullscreen display mode, and 2 open with 5 assumed               |
| 8   | yes   | Real: all twelve questions read to the end by keyboard at both sizes, then typing in the prompt  |
| 9   | yes   | Real, newest for resuming both ways; `/clear` in all three                                       |
| 10  | yes   | Real, newest: one message, both questions in it, nothing on screen                               |
| 11  | yes   | Real in 2.1.299 and 2.1.325; a test that the guide names 2.1.333 and 2.1.328                     |
| 12  | yes   | Tests                                                                                            |
| 13  | yes   | Real, newest: one write for a turn with two calls of each tool, none for a turn without a change |
| 14  | yes   | `scripts/test_mod.py` and `tests/test_plugin_manifests.py`                                       |
| 15  | yes   | `guidance.test.ts`: 3,381 characters. `tests/test_plugin_manifests.py` for the setting and guide |
| 16  | no    | Open, see above                                                                                  |

**`/clear` and `/resume` inside a running session,** in all three versions, each with the pane open
and followed by a question, a note and the strip: no count, list or note carried over. A new
conversation started at 1.1. The resumed one never gave a number again, also where its list was
lost.

**Two copies of Claude Code on one resumed session** (newest) read and write the same stored counts.
Asking one after the other, they gave 2.1 and 3.1. Asking at the same moment, both gave 4.1, each
in its own conversation. Within one conversation no number was given twice, so nothing was
changed. When the session was resumed afterwards, it had the list of the copy that wrote last,
without the other's questions, and the next number was one that neither had used.

## What the spec and plan got wrong

- **Before 2.1.333** the list is lost on resuming, not only in 2.1.299. The spec is corrected.
- **Rule 8** said nothing of closing as assumed at the size limit. Corrected.
- **The plan's order for the strip's first row** was not enough at 40 columns: the cut took the end of
  the command. The count of those not shown is now left out when the row does not fit.
- **The strip coming back when the pane closes** cannot be tested in the mod's own tests, which
  cannot raise that event. It was seen in real sessions in 2.1.325 and the newest.
- **A write that lasts with the conversation** must spell `lasts: "transcript"` at the call. Claude
  Code refuses one that passes it by a name.
- **Confirmed in a real session:** the message after `/compact` is lost when Claude Code is closed
  before the next message.

## Documentation entries

- **Updated:** `docs/guide/ai-harness.md`, `README.md`, `CONTRIBUTING.md`, and this item's release
  notes and changelog. The `documentation-sync` skill was invoked over the whole change.
- **Not needed:** the skills (criterion 14), `skills/configure/` (no TCW key), `docs/guide/jira.md`,
  `docs/development/documentation.md`, `docs/development/use-cases.md` and `examples/`.
