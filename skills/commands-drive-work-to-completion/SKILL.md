---
name: commands-drive-work-to-completion
description: Drive a TCW work item from wherever it is through implement, review and qa, to completed where the agent may record the qa verdict, or to qa for a person where it may not.
when_to_use: Use when a user asks to drive, finish, or take a TCW work item to completion from wherever it stands — through implementation, review and qa, recording the qa verdict where the project lets the agent, and asking a person for it where the project or the backend says a person decides.
allowed-tools: Bash(tcw *), Read, Edit, Write
metadata:
    author: Brian Cefali
license: Apache-2.0
dynamic_skill: false # which skills a project may override, and why: ../README.md
---

**Version check.** Under Claude Code, skip this: the session-start hook already ran it. Under any other harness, once per session before your first `tcw` command, run `bash "<plugin>/scripts/check_versions.sh"`, where `<plugin>` is two folders above the folder holding this `SKILL.md`, and pass on anything it prints to the user.

Use the `work` skill. This skill covers **the current stage through qa**, and
the move to `completed` where the agent records the qa verdict.

**Find your place** as the `work` skill says: the item's stage from
`tcw work show <slug>`, then the newest handoff, then the stage's text,
loaded with the `stage-prompt` skill (`tcw work stage prompt <stage> <slug>`
without it, reading all of its output).

**Before implement begins,** ask the user who does the remaining stages, with
the `run-stages` choice, run as a command of its own:

```sh
tcw work choice run-stages <slug>='<one line about what remains>'
```

Show the user what it prints as its rules say, and do what the option they pick
tells you. The line about the item may be left out; write it in single
quotes, without an apostrophe, so that the shell runs nothing in it. When your `tcw` has no such command, ask in your own
words. Whatever the answer, the `work` skill's rules hold: stages may go to a
subagent, moves never do, and a stage handed over follows its rule on briefs.

**Then, stage by stage:**

1. Load the stage with the `stage-prompt` skill, or without it as the `work`
   skill's "Stages" says, and follow it. A stage handed to a subagent goes
   through `stage-subagent`, or a brief that follows the rule on briefs.
2. When its output is written, run `tcw work advance <slug>`. On a refusal,
   read what it says, fix what it names, and run it again. Do not use
   `--force` without the user's agreement, given for that move.
3. A rejected review or qa round sends the item back to implement; the
   implement prompt says how to read the rejection. Keep going.

**Review** follows the review prompt, which says who reviews. Where it asks
for a separate reviewer and your harness has the `reviewer` agent, use that.

**Qa** depends on who decides its verdict:

- **TCW's own qa text on the filesystem:** run qa, write the round with its
  verdict, and advance; an accepted item reaches `completed`.
- **The project's qa prompt says a person decides:** run the scenarios, show
  the person the evidence, ask for `accepted` or `rejected` with a reason,
  and write the round recording their decision with `decided-by`, as the
  prompt says. Then advance.
- **The backend keeps qa** (in Jira, the ticket's move is the verdict): run the
  scenarios if the prompt asks, post the findings, and ask the person who
  decides for the verdict. When they give it in this conversation, record it
  with `tcw work advance <slug> --to completed` or `--to implement`, and a
  `--reason` naming them, as the qa prompt says. An instruction given before
  the findings, such as "drive it to completion", is not a verdict. With no
  verdict, stop at qa for that person.

**Before reporting done,** say what changed, the documentation entries the
change fired and how each was answered, and any follow-up items created. A
stage that could not finish stops the run: report where the item is and why.
