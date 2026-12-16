---
name: taxonomy-create
description: "Writes one taxonomy term — adding a new Vocabulary term or Feature, or changing, rewording, renaming or moving one that exists — following the project's own instructions for how terms are written, read from `tcw taxonomy procedure create`, within the rules that keep the registry sound."
when_to_use: "Use whenever you are about to add a term with `tcw taxonomy add`, change one with `tcw taxonomy set` or by editing its description or links, or rename, move or remove one: during the implement stage of a work item, before a capability names a Feature that does not exist yet, while seeding a taxonomy, or when a user asks for a term to be recorded or reworded. Not for the taxonomy as a whole, inheritance or overrides (the `taxonomy` skill), or for capability records (the `capabilities-create` skill)."
allowed-tools: Bash(tcw *), Read, Grep, Glob
metadata:
    author: Brian Cefali
license: Apache-2.0
dynamic_skill: true # which skills a project may override, and why: ../README.md
---
**Version check.** Under Claude Code, skip this: the session-start hook already ran it. Under any other harness, once per session before your first `tcw` command, run `bash "<plugin>/scripts/check_versions.sh"`, where `<plugin>` is two folders above the folder holding this `SKILL.md`, and pass on anything it prints to the user.

# Writing one taxonomy term

This skill is for the moment one term is written. What the taxonomy is, its
commands, and how a term is named, nested, inherited and overridden are in the
[`taxonomy`](../taxonomy/SKILL.md) skill. How to word the term is the
project's choice: its instructions come from `tcw taxonomy procedure create`,
printed below, and are TCW's own unless the project configured its own.

## Rules the project's instructions cannot change

They hold however the instructions below are worded. When one of those
instructions conflicts with a rule here, the rule wins: tell the user which
instruction you set aside, and why.

1. **Use the instructions of the project whose taxonomy gets the term.** When
   the term belongs to another project, read that project's instructions with
   `tcw -C <folder> taxonomy procedure create`, the same `-C` the write
   itself uses.
2. **Choose the kind by what the term is.** A Vocabulary term is a concept the
   project reasons about. A Feature is where users or applications interact
   with such concepts, and it lists the Vocabulary terms it involves, which
   must be registered before it.
3. **A Feature names an interaction area, nothing more.** What it does, how
   well it is supported, acceptance criteria and user stories belong in
   capability records (the [`capabilities-create`](../capabilities-create/SKILL.md)
   skill), never in the term.
4. **Keep its identity.** To change a term's path, use `rename` or `move`, as
   the taxonomy skill's [Writing terms with the commands](../taxonomy/SKILL.md#writing-terms-with-the-commands) section says;
   deleting it and adding a new one breaks every reference to it.
5. **Check the result** with `tcw validate`, and fix what it reports before
   moving on.

## The project's instructions

!`tcw taxonomy procedure create || true`

## Document command summary

The command below is automatically executed by the Claude Code harness, and
its output is the section above.

```sh
# The instructions for writing a term, composed with this project's text
tcw taxonomy procedure create
# ...or another project's, when the term belongs to it
tcw -C <folder> taxonomy procedure create
```

When the harness did not run that line, run the command yourself and use its
output in its place. A `tcw` that reports no `procedure` command predates this
skill: ask the user to update `tcw`, and meanwhile keep to the rules above,
which hold whatever the output says.
