---
name: stage-prompt
description: Loads one lifecycle stage's complete instructions for a TCW work item into this conversation, exactly as `tcw work stage prompt` composes them. Takes the stage, then the item (none for `inbox`).
when_to_use: Use before working any stage of a tcw work item (inbox, request, spec, plan, implement, review, qa, postmortem) — whenever an instruction says to read a stage's text with `tcw work stage prompt <stage> <item>`. Pass the stage first and the item second; for `inbox`, pass the stage alone.
arguments: [stage, item]
allowed-tools: Bash(tcw *)
metadata:
    author: Brian Cefali
license: Apache-2.0
dynamic_skill: true # which skills a project may override, and why: ../README.md
---
**Version check.** Under Claude Code, skip this: the session-start hook already ran it. Under any other harness, once per session before your first `tcw` command, run `bash "<plugin>/scripts/check_versions.sh"`, where `<plugin>` is two folders above the folder holding this `SKILL.md`, and pass on anything it prints to the user.

## The `$stage` stage

What follows is the stage's whole text, composed with this project's own, and
the only source of instructions for the stage. Read it to the end, and follow
it.

!`tcw work stage prompt '$stage' '$item' 2>&1 || true`

## If the text above is not the stage's text

**If the text above is a preview of a saved file**, the output passed Claude
Code's limit for text shown inline. Read that file in parts until its last
line before acting.

**If you see the command line above as literal text**, starting with an
exclamation mark, your harness did not run it (Codex, Pi). Run
`tcw work stage prompt <stage> <item>` yourself, with the stage and item from
the request, and read all of its output before acting. Do not pipe it through
`head`, `tail`, `sed`, `grep`, `awk` or `cut`, and do not work from a summary.
If one read cannot hold it, save it to a file and read the file in parts to
the end.

**If you see nothing at all between the paragraph above the command and this
section**, the command ran and printed nothing: this project has silenced the
stage, and there are no instructions to follow.

## Document command summary

The command below is automatically executed by the Claude Code harness, in the
place shown above.

```sh
# Get the stage's whole text: TCW's own, composed with this project's
tcw work stage prompt '$stage' '$item' 2>&1
```

If your harness did not run it, run it yourself, with the stage and the item,
and read all of its output as the stage's instructions.
