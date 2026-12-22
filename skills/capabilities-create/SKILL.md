---
name: capabilities-create
description: "Writes one capability record — adding a new one, or changing, rewording, renaming or moving one that exists — following the project's own instructions for how capabilities are written, read from `tcw capabilities procedure create`, within the rules that protect the ledger."
when_to_use: "Use whenever you are about to add a capability with `tcw capabilities add`, change one with `tcw capabilities set` or by editing its description, or rename, move or remove one: during the implement stage of a work item, while seeding a ledger, or when a user asks for a capability to be recorded or reworded. Not for declaring a change in a spec's `capabilities.yaml`, inheritance, overrides or the ledger as a whole (the `capabilities` skill), or for taxonomy terms (the `taxonomy-create` skill)."
allowed-tools: Bash(tcw *), Read, Grep, Glob
metadata:
    author: Brian Cefali
license: Apache-2.0
dynamic_skill: true # which skills a project may override, and why: ../README.md
---
**Version check.** Under Claude Code, skip this: the session-start hook already ran it. Under any other harness, once per session before your first `tcw` command, run `bash "<plugin>/scripts/check_versions.sh"`, where `<plugin>` is two folders above the folder holding this `SKILL.md`, and pass on anything it prints to the user.

# Writing one capability

This skill is for the moment one capability record is written. How the
ledger works, its commands and how a change is declared are in the
[`capabilities`](../capabilities/SKILL.md) skill. How to word the record is
the project's choice: its instructions come from
`tcw capabilities procedure create`, printed below, and are TCW's own unless
the project configured its own.

## Rules the project's instructions cannot change

Follow these whatever the instructions below say. Where the two disagree,
follow these and tell the user which instruction you did not follow, and why.

1. **Use the instructions of the project whose ledger gets the record.** When
   the record belongs to another project, read that project's instructions
   with `tcw -C <folder> capabilities procedure create`, the same `-C` the
   write itself uses.
2. **Look for a contradiction before writing.** Search the standing ledger
   for the capability the change touches and any it could conflict with:
   `tcw capabilities search <term>`, `tcw capabilities show <path>`, adding
   `--scope up` for inherited ones. A new record must not quietly contradict a
   `Supported` one, and a status must match what the product does. Whether two
   records really contradict each other is for a person to decide: show them
   the candidates instead of overwriting.
3. **Give the status the product really has.** `Supported` when it works;
   `Partial` when it works with a gap, and that gap is written in its `Gaps`
   field; `Missing` only for a gap the team has acknowledged, never as a plan;
   `Omitted` only when the product deliberately does not have it; `Delegated`
   only in a parent whose inheriting projects each set their own. A behavior
   that was folded into another capability is removed, not marked `Omitted`.
4. **Link only registered taxonomy.** A `Feature` or `Subject` names a term
   that already exists. When the right Feature does not exist yet, write it
   first with the [`taxonomy-create`](../taxonomy-create/SKILL.md) skill, then
   link it; never put an unregistered name in the record.
5. **Keep its identity.** To change a capability's path, use `rename` or
   `move`, as the capabilities skill's
   [Changing the records](../capabilities/SKILL.md#changing-the-records-at-implement)
   section says; deleting it and adding a new one breaks every reference to it.
6. **Check the result** with `tcw validate`, and fix what it reports before
   moving on.

## The project's instructions

!`tcw capabilities procedure create || true`

## Document command summary

The command below is automatically executed by the Claude Code harness, and
its output is the section above.

```sh
# The instructions for writing a capability, composed with this project's text
tcw capabilities procedure create
# ...or another project's, when the record belongs to it
tcw -C <folder> capabilities procedure create
```

If your harness did not run it, run it yourself and follow its output in place
of the line above. If `tcw` says `procedure` is not a command, the installed
`tcw` is older than this skill: tell the user to update it, and follow the
rules above. The rules on this page apply whatever that output says.
