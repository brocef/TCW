---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at `b62b8873e` by a separate read-only agent that did not write the code. The lead session
checked each finding below against the code, and accepts all five. The code itself is right. What must
change is wording and tests.

## Checks

- The new and changed tests, on Python 3.11, 3.12 and 3.13: 359 passed on each.
- `tcw validate`: 0 errors. 26 deliberate breaks, of which the new tests caught 19.
- The whole suite was not run in this round. The implement round reports 11839 passed, 201 skipped.
- Not run: Windows, PowerShell, a real model.

## What implement must do

1. **Name the right version.** The release note, `skills/configure/references/work.md` and
   `docs/development/use-cases.md` say that TCW 4.5.0 refuses `work.choices`. 4.5.0 is not released, and this
   change goes into it. 4.4.2 was run, and refuses the key.
2. **Leave the review to someone else.** The instruction of the option `here` says "Work every remaining stage
   yourself" (`tcw/work/choices.py`). The review stage wants a reviewer who did not write the code.
3. **Say everywhere to leave apostrophes out of a note.** One ends the single quotes, and the shell then runs what
   follows: in bash, `'don't $(touch f) can't'` made the file. Missing in
   `skills/commands-drive-work-to-completion/SKILL.md`, `tcw work choice --help` and
   `skills/work/references/commands.md`.
4. **Test what the instructions allow.** With the instruction of `keep`, `leave`, `discuss` or `here` turned
   round, no new test failed. The same holds for `discard` without asking for a missing reason, the rule to
   follow the option picked, and the advice on apostrophes.
5. **Correct the implement round.** Python 3.11 was on this computer. 3.11.18 refuses `--json` between the choice and
   the items, as it does `--no-exec` in `tcw work procedure` and `tcw work stage prompt`. The help says to put it last,
   so nothing else changes.

## Criteria

| #   | Result | Evidence                                                                                         |
| --- | ------ | ------------------------------------------------------------------------------------------------ |
| 1   | met    | the command run for the three choices, as text and as JSON                                       |
| 2   | met    | run with `inherit: true` first, last and absent                                                  |
| 3   | met    | 44 odd values tried in the configuration                                                         |
| 4   | met    | the variable run by hand; the personal files and the parent by the author's tests, read and run  |
| 5   | met    | 34 names gave the exit codes `tcw work path` gives, with nothing on standard output for an error |
| 6   | met    | run                                                                                              |
| 7   | met    | the texts read                                                                                   |

The records in `capabilities.yaml` exist and say what the code does.
