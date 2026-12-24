---
verdict: rejected
judges: 3
---

# Review round 3

A third reviewer, who wrote none of the code and changed nothing, checked only the difference of implement round 3, at `477a74d99`, and asked for one
fix. The lead session agrees.

## What implement must do

**Hold a question that another program shows.** Where a program such as VS Code runs Claude Code and shows its questions, `approver` is "host", and
Claude Code's published types say so. The condition in `hooks/mod/holding.ts` takes only "person". In 2.1.358, with a stand-in for that program, the question
came at once while keys were pressed in `/tcw-browse`, and after 7.9 seconds with the code before round 3. In 2.1.333 it was the same. Hold each call
that has an approver, whoever it is. The reviewer tried that: 8.0 seconds, and in "dontAsk", where the approver is absent, no wait. Add tests with
"host" in a known mode and in auto mode, and correct the spec, the plan, the changelog and the comment, which name "person" alone.

Not shown: whether the question in the real VS Code takes the keyboard from the pane.

## What was right

- In the terminal: a subagent in "default" in a session in "dontAsk" was asked after 8.2 seconds, and the command ran only after Enter.
- **In a session in auto mode a subagent's own mode does not count.** In 2.1.358 commands of subagents in "default" and in "dontAsk" both went to auto
  mode's own check, and nobody was asked. Claude Code's documentation says the same.
- In "bypassPermissions" with a rule that asks, and in "acceptEdits" with a subagent in "dontAsk": asked after 8.3 and 8.2 seconds.
- Claude Code's decision is handed on unchanged on every path.

## Criteria

1 to 10 are met, as in round 2: only `holding.ts` and documents changed since. 11 is met in the terminal, and not where another program shows the question.
