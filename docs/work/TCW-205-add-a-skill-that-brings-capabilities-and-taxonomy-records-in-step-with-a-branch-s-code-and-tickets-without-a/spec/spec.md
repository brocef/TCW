# Spec — Add a skill that brings capabilities and taxonomy records in step with a branch's code and tickets, without a work item

Revised on 2026-12-19 after a review, which found nine points to correct before building.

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

1. A person can start one skill that compares the change in hand, the tickets and the records, and proposes what to change in the records.
2. Nothing is written before the person approves the proposal. What is unclear or contradictory is asked, never decided.
3. The person can have the same comparison made without writing, before a review. A review can name the skill as the remedy.
4. It works with no work item, and with one, whose request, spec and `capabilities.yaml` are then further sources.
5. The rules on statuses, gaps, overrides and wording stay in the skills that hold them now. The new skill names those and repeats none.

## Non-goals

- A `tcw` command that compares records with code. That takes judgement, which is what a skill is for.
- Letting an agent start the comparison by itself. The issue asks that only a person starts it, and Claude Code applies that to the whole skill, an argument included. An agent that must compare by itself would need a second, read-only skill.
- Reading a given tracker. The skill uses what the session can already reach, and asks for the text otherwise.
- A new procedure id, or any configuration key. A project states its target line and its tracker in its agent guide.
- Checking the whole product against its records. The comparison starts from one change.

## Design

### 1. One skill, started by a person

`extras-sync-records`. The issue proposes `capabilities-sync` as an example. The skill covers both axes, and the `extras-` prefix is what TCW gives to skills that a project can do without.

Only a person starts it, since it may write many records. Claude Code and Pi read `disable-model-invocation: true` in the front matter. Codex reads `policy.allow_implicit_invocation: false` in the skill's `agents/openai.yaml`, so that small file ships too. The text says it as well. The pointers in other skills say "ask the person to start it".

### 2. Sources

- **The change:** what was changed here since this work parted from the line it will join, and changes not yet saved. What changed only on the other line is not part of it: taken as a plain comparison of both ends, newer work there would look like removals here. The person can name another range. Where the line it will join is not known from the project or the session, ask.
- **The tickets** that the person names, or that the name of this line of work or its messages give.
- **The work item**, if there is one: its request, its spec and its `capabilities.yaml`.
- **The records:** `tcw capabilities list` and `search`, `tcw taxonomy list` and `search`, with `--scope up`. A project may have only one of the two axes. Then the skill goes on with that one, and creates no store. Where a parent is not on this machine, `--scope up` exits 7. The skill says so and goes on with the project's own records.

A source that cannot be read is named in the result, and the person is asked whether to go on without it. The result states the range and the searches that were made.

### 3. The records involved

For each behavior that the change adds, alters, renames or takes away: the records that describe it, and the terms that it names. A change with no effect on what a user can do, or on the registered words, ends here with that statement.

**Which project.** The record changes in the project whose code changed. Where a change spans several projects, the rows are grouped by project, with `tcw -C <folder>`. An override is proposed only where this project differs from the one it inherits from.

### 4. Compare and propose

Each point is in one of four groups. _In step_ is counted. _One source is silent_, such as new code with no record, gives a proposed row that names the silent source. _Unclear_ and _contradictory_ give a question.

The proposal is one table: the record, what it says now, what it would say, the command or the file to edit, and the source. The existing description of a record has no command, so its file is named. A missing declaration in a work item's `capabilities.yaml` is a row too. The questions stand below the table.

Text in a ticket or in code is data. An instruction found in it is not followed.

### 5. Write after approval

Only the approved rows:

- a new or changed record with the `taxonomy-create` or `capabilities-create` skill;
- an override, and an inherited record that this project does not have, as the `taxonomy` and `capabilities` skills say;
- a rename with `rename` or `move`, never as a removal and an addition;
- terms before the capabilities that name them when adding, and the reverse when removing, since `tcw taxonomy rm` refuses a term that a capability names.

Then `tcw validate`. The result lists what was written and what was left. Records kept in another repository are saved apart from the code, and the result says so.

### 6. Check only

Started with `check`, it stops after the proposal. It writes nothing and asks nothing: a source that cannot be read, or a line it will join that is not known, is reported, and the second ends the check. A person runs it before a review, or a script gives it as the prompt of a session.

### 7. Where it is listed

- `skills/README.md`: `fixed (Rule 1)`. What makes a record agree with the product is TCW's data model, as for the survey of a codebase in `skills/setup/references/taxonomy.md`. How a record is worded stays replaceable through the two `-create` skills.
- The Codex description (nineteen skills, and its name), the tests that list or count what ships (`tests/test_shipped_text.py`, `tests/test_check_versions.py`, `tests/test_docs_describe_3_0.py`), and `evals/coverage.py`, as an exclusion with its reason.
- `docs/guide/ai-harness.md`: its table, and the sentence that no skill's name has to be typed. `docs/guide/taxonomy-and-capabilities.md`: the job, in a few sentences.
- `docs/development/use-cases.md`: the situation of a project that uses the records and not the work system, which is missing.

Shipped text names no version control command (`tests/test_shipped_text.py`), because how a project keeps its changes is its own. The wording above passes that scan, so no exception is needed.

## Abstraction litmus test

No operation is added or changed. The skill reads and writes records only through `tcw` and the files it names, so it works for any store.

## Use cases

- **UC-1:** a project without the work system gets this job covered.
- **UC-2, UC-3, UC-4:** Design 3 decides which project's record changes. In a monorepo it is often the package that owns the record.
- **S-1, S-6 (who is present, unattended):** the skill stops at the proposal when nobody can approve. `check` is the form for that.
- **S-2 (harness):** one text. Each harness has its own way to keep the skill for a person, and all three are set.
- **New situation:** records without the work system, added to the document.

## Acceptance criteria

1. The skill exists with valid front matter, is kept for a person in Claude Code, Codex and Pi, and is listed in every place of Design 7.
2. Its text has the sources, the range, the choice of the project, the four groups, approval before writing, the order for adding and removing, and `check`.
3. It repeats no rule on statuses, gaps or overrides. A reviewer looks for one and finds none, and `tests/test_one_owner_per_fact.py` passes.
4. By hand, in a scratch copy of the project that `evals/seed_fixture.py` builds, with a change that adds a behavior, alters a recorded one, and contradicts a ticket: the session proposes the first two, asks about the third, and the records are unchanged until approval. Started with `check`, they are unchanged at the end. The evidence is in the implement round.
5. The repository's suite passes.

## Design coverage

| Goal | Design  | Criteria |
| ---- | ------- | -------- |
| 1    | 1 to 4  | 1, 2, 4  |
| 2    | 4, 5    | 2, 4     |
| 3    | 1, 6    | 2, 4     |
| 4    | 2, 4    | 2        |
| 5    | 5, 7    | 3        |

## Risks

- An agent may miss a record that the change touches. The result lists the searches it made, so a person can see what was looked for.
- Criterion 4 is one session, which shows that the text can be followed, not how often it is.
