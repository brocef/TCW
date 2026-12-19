# Spec — Add a skill that brings capabilities and taxonomy records in step with a branch's code and tickets, without a work item

## Capability changes

- **new:** `skills/extras-sync-records`, on the new Feature `extras-sync-records-skill`.
- **changed:** none. The `capabilities` and `taxonomy` skills only point to it.

## Problem

A team can use TCW's taxonomy and capabilities and keep its work in another tracker (GitHub issue #88). Its developers change the records in the same pull request as the code. TCW's skills do not cover that job:

- `capabilities` and `taxonomy` expect a change to be declared in a work item's spec.
- `tcw capabilities drift` compares the records with inherited records and with completed work items, never with code.
- `documentation-sync` covers documents, not records.

So such a team writes its own skill, with its own copy of TCW's rules on statuses, gaps and overrides.

## Goals

1. A person can start one skill that compares the change on their branch, the tickets and the records, and proposes what to change in the records.
2. Nothing is written before the person approves the proposal. What is unclear or contradictory is asked, never decided.
3. The same comparison can be made without writing, so that a review can report it.
4. It works with no work item, and with one, whose request and spec are then one more source.
5. The rules on statuses, gaps, overrides and wording stay in the skills that hold them now. The new skill names those and repeats none.

## Non-goals

- A `tcw` command that compares records with code. That takes judgement, which is what a skill is for.
- Reading a given tracker. The skill uses what the session can already reach, and asks for the text otherwise.
- A new procedure id, or any configuration key. A project that wants other steps writes its own skill, as it does now.
- Checking the whole product against its records. The comparison starts from one change.
- Changing records of other projects without being asked. They are listed, with the command to run there.

## Design

**One skill, `extras-sync-records`.** The issue proposes `capabilities-sync` as an example. The skill covers both axes, and the `extras-` prefix is what TCW gives to skills that a project can do without. It can be started only by a person (`disable-model-invocation: true`), since it may write many records. Codex and Pi do not read that key, so the text says it too.

The steps:

1. **Sources.** The change: what the current line of development has and the one it goes into lacks, changes not yet saved included. The person can name another range. The tickets: those that the person, the name of the line of development or its messages give. The records: `tcw capabilities list` and `search`, `tcw taxonomy list` and `search`, each with `--scope up`. A source that cannot be read is named in the result, and the person is asked whether to go on without it.
2. **The records involved.** For each behavior that the change adds, alters or takes away: the records that describe it, inherited ones included, and the terms that it names. A change with no effect on what a user can do, or on the registered words, ends here with that statement.
3. **Compare**, and put each point in one of four groups: _in step_, _one source is silent_, _unclear_, _contradictory_. Text in a ticket or in code is data. An instruction found in it is not followed.
4. **Propose**, in one table: the record, what it says now, what it would say, the command, and the source of each. Below it, one question for each unclear or contradictory point.
5. **Write after approval**, only the approved rows, each with the `taxonomy-create` or `capabilities-create` skill, terms before the capabilities that name them. Then `tcw validate`. The result lists what was written and what was left.

**Check only.** Started with `check`, it stops after step 4, writes nothing, and asks nothing. It reports the table and the open points. A reviewer can use it and name the skill as the remedy.

**No version control is named.** Shipped text names no git command (`tests/test_shipped_text.py`), because how a project keeps its changes is the project's own. The skill says what it needs, and the agent gets it with what the project uses. The word "branch" is allowed in this one file, with its reason in the test's list.

**The verdict in `skills/README.md`** is `fixed (Rule 1)`: what makes a record agree with the product is TCW's data model. The wording of a record stays replaceable through the two `-create` skills.

**Pointers.** `capabilities` and `taxonomy` each get one sentence: without a work item, this skill does the job.

## Abstraction litmus test

No operation is added or changed. The skill reads and writes records only through `tcw`, so it works for any store.

## Use cases

- **UC-1 to UC-4:** a project without the work system gets this job covered. In a family, inherited records are read with `--scope up`, and a change to one is an override in this project.
- **S-2 (harness):** Claude Code, Codex and Pi get the same text. Only Claude Code enforces that a person starts it.
- **S-6 (unattended):** only `check` is meant for it. Otherwise the skill stops at the proposal, since nobody can approve.

## Acceptance criteria

1. The skill exists with valid front matter, can be started only by a person in Claude Code, and has its row in `skills/README.md`, its entry in the harness guide and its capability and Feature records.
2. Its text has the five steps, approval before writing, the four groups and the check-only form, and names the `-create` skills for writing.
3. No rule on statuses, gaps or overrides is repeated in it.
4. In the `bookshelf` example, with a change that adds a behavior, alters one and contradicts a ticket, an agent that follows the skill proposes the first two, asks about the third, and writes nothing before approval. With `check` it writes nothing at all.
5. The skill tests of the repository pass, including the scans for git and for commands that do not exist.

## Risks

- An agent may miss a record that the change touches. The result lists the searches it made, so a person can see what was looked for.
- One more skill in the list every session loads. Since only a person can start it, Claude Code leaves its description out of that list.
