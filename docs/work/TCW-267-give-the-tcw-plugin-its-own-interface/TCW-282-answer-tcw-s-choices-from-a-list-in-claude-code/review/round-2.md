---
verdict: rejected
judges: 2
---

# Review round 2

A second reviewer, who wrote none of the code and changed nothing, checked implement round 2 at `6dcb49b65`, with sessions of
their own in simulated terminals and a stand-in for the model, and ended with NOT DONE for one fault. The lead session read the
difference and the code at each finding, and agrees.

## What implement must do

1. **In a session in "dontAsk", the question of a subagent with a permission mode of its own is no longer held.** Must change. Point
   2 of review round 1 asked for this and was wrong: `modeOf` (`hooks/mod/holding.ts`) reads the mode of the session, and a subagent whose
   definition says `permissionMode: default` can ask a person all the same. In 2.1.358 its question came 0.1 seconds after it was due,
   and an Enter meant for `/tcw-browse` ran the command. With the code of round 1 the question came after 8.3 seconds.
   The input of `tool.check` says it for each call: `approver` is "person" where a person can be asked, and absent where nobody can be.
   Go by that and not by the session's mode.
2. **A subagent in "dontAsk" in a session in "default" is held for 8 seconds, although nobody is asked.** The same change
   should end it: where the mode is known, hold only what has the approver "person". First see in sessions that every version
   which tells the mode also gives `approver` for a question that a person gets, for Claude's own questions and plans too. If one
   does not, hold there as before, and name what remains. A question that is missed is worse than a wait for nothing.
3. **The sentences that say that nobody is asked in "dontAsk"** are wrong for such a subagent: spec rule 5 and its dated note, the plan, the guide, the
   changelog and a test's name.
4. **Small:** a test that a backslash before a line break with a carriage return stays, as in bash; and in the spec's rarer differences, a
   variable's name that follows `$`, a backslash and a line break inside double quotes, which is read as text.

## Accepted as they are

- At 30 columns the line above the options has two marks of omission and no note. The question stands on the final page, and so few columns are rare.
- If another choice were opened in the moment while a text is on its way to the prompt, the old text would be noted as put for the new one.
  The code before this round did that too, and neither the reviewer nor the lead session sees how a person would do it.
- `ceiling` stays out. The published types do not say that a person is asked because of one.

## Criteria

| Criterion | Result  | Evidence                                                                                                                             |
| --------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| 1 to 10   | met     | The reviewer's sessions, tests and a million random steps through the answers; the set-ups they left out are in the implement rounds |
| 11        | not met | Point 1                                                                                                                              |

Points 1 and 3 to 6 of review round 1 are done. The reviewer broke 19 rules on purpose, and tests noticed 18; point 4 is the other. The records in
`capabilities.yaml` are there and say what the code does.

## Checks

By the implementer on `8e585fdbf`: the whole suite, 11927 passed and 201 skipped; `scripts/test_mod.py`, 1415 passed; `tcw validate`, 0 errors and 0
warnings. The next round needs them on the final code.
