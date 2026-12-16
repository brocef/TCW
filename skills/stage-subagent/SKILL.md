---
name: stage-subagent
description: Hands one lifecycle stage of a TCW work item to a subagent that starts with the stage's complete instructions, exactly as `tcw work stage prompt` composes them, and waits for its report. Takes the stage, the item, then any notes for the subagent.
when_to_use: Use when a session dispatches a stage of a tcw work item (spec, plan, implement, review, qa, postmortem) to a subagent rather than working it itself. Pass the stage, the item, then any notes the subagent needs, such as the folder to work in or which rejection to answer. Not for inbox or request, which are never handed over.
arguments: [stage, item]
context: fork
agent: general-purpose
background: false
allowed-tools: Bash(tcw *)
metadata:
    author: Brian Cefali
license: Apache-2.0
dynamic_skill: true # which skills a project may override, and why: ../README.md
---
**Version check.** Under Claude Code, skip this: the session-start hook already ran it. Under any other harness, once per session before your first `tcw` command, run `bash "<plugin>/scripts/check_versions.sh"`, where `<plugin>` is two folders above the folder holding this `SKILL.md`, and pass on anything it prints to the user.

## Stages that are never handed over

If the stage is `inbox` or `request`, or the stage text below says a person
decides its verdict (qa on such a project), stop at once and return that this
stage is not handed to a subagent: the session that sent you works it with the
person. The stage named here is `$stage`.

## You are working one stage for another session

You are a subagent working one stage of one work item for the session that
sent you. The stage's full text follows; read all of it and do the stage's
work.

- **You do not move the item.** Where the text says to run `tcw work advance`
  or `tcw work discard`, stop instead, and report what you wrote and the move
  you would make. The session that sent you makes every move.
- **If the text asks the user something,** return the question, with what you
  have done so far. You cannot reach them. The session that sent you answers
  by invoking this skill again with the answer in its notes, and the new
  subagent starts without your context, so leave what it needs in the stage's
  files.

!`tcw work stage prompt '$stage' '$item' 2>&1 || true`

## Notes from the session that sent you

Notes from the session that sent you: $ARGUMENTS

The notes begin with the stage and the item, then anything the session added,
such as the folder to work in or which rejection to answer.

## If the text above is not the stage's text

**If the text above is a preview of a saved file**, the output passed Claude
Code's limit for text shown inline. Read that file in parts until its last
line before acting.

**If you are reading this in your own session rather than as a subagent's
first message** (Codex, Pi, or a harness that does not fork), do not act on it
as a subagent. Hand the stage over as the `work` skill's rule on briefs says,
or work it yourself with the `stage-prompt` skill.

## Document command summary

The command below is automatically executed by the Claude Code harness, in the
place shown above.

```sh
# Get the stage's whole text: TCW's own, composed with this project's
tcw work stage prompt '$stage' '$item' 2>&1
```

If your harness did not run it, the subagent was never started: see the
section above.
