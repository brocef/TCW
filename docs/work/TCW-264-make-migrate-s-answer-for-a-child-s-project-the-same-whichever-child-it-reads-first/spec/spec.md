# Spec — Make migrate's answer for a child's project the same whichever child it reads first

## Capability changes

None. The record of `tcw migrate` does not describe how it places relatives.

## Reproduction

On 2026-12-19, at commit 46b3725da. `ws`, 3.x, has the TCW 4 children `three` and `four`. `four` names the child `one`, which the search finds beside it. `three`, which is below `four`, has a manifest that places `one` in another folder that holds a copy. With the children listed `three`, `four` the run stops with B20. Listed `four`, `three` it goes through.

The request says that TCW 4 accepts the result, since `tcw validate` gives no error in `ws`. That does not hold for every question: `tcw project path one` refuses there in both orders, and asks for a manifest entry. In layouts where the links name each other, `tcw validate` gives the same error. So the run must stop in both orders, as TCW-166 and TCW-221 decided for two manifests.

Of 2,000 random families, each migrated with up to five orders of its children and upstreams, 36 gave another result for another order: 10 went through in one order and stopped in another, two wrote other files, and 24 differed only in the text.

## Problem

`tcw/migrate/family.py` predicts where TCW 4 will place the projects that a migrated relative names. It differs from TCW 4 (`tcw/store/project.py`) in these ways:

- `_answer` asks each question once, and `_consulted` looks only at the manifests of projects read so far. TCW 4 reads all children of a project before it asks about theirs, and afterwards compares each answer of its search with the manifests read since (`_recheck_search_answers`). `_settle` does that only for two manifests.
- The disagreement is also reported where TCW 4 does not meet it: where the manifest is of a project that TCW 4 does not read in this run, and where the migrated project's own new manifest is read first and agrees with the search.
- Answers and conflicts are kept by the ID of the project that asks. Where the family has two copies of it, one copy's answer stands for the other's. Likewise `read` gives the copy read first, also where another folder was placed.
- Of several manifests that place a project in one folder, B20 names the one read first.

## Goals

- For one set of files, the run stops or goes through, and writes the same files, in every order in which TCW 3 itself would have used the same projects.
- It stops for a search and a manifest that disagree where TCW 4 would refuse. The cases known to be left are under Non-goals.

## Non-goals

- Orders that decide in TCW 3. Its first entry that places a project counts, so with two copies of a project the order chooses the copy. The migration keeps that choice.
- The rule of TCW-166 that two manifests which disagree stop the run, whether or not TCW 4 reads both.
- The second case of the ticket's first comment, where the answer depends on which project is asked for first. It shows only in the lookups. A whole run of that layout stops in both orders, as TCW 4 does.

- Results that TCW 4 refuses and the run does not stop for, which this change does not set out to find. Of 1,000 random families, 35 go through so, against 43 before:
    - 24 hold two copies of a project, of which TCW 4 reads both (`duplicate project id`).
    - In 6, TCW 4 finds two folders that declare a project beside the one that asks.
    - In 5, the search from a migrated relative finds one copy, and only the entry this run writes names the other. One of these stopped before, over another copy of that relative, which TCW 4 does not read.
    - A conflict above an upstream project, whose parents are not asked when nothing needs them, also goes through (layouts of the second review).

## Design

- **The lookup** (`_decide`) takes the manifests of every project placed so far, in the order in which TCW 4 consults them once it has read them all (`_could_consult`), without those that TCW 4 does not read in this run (`_read_too`): it reads what is above the migrated project, and its children and theirs.
- **The later comparison** (`_settle`) also covers what the search answered, or where it found two. It takes the first entry TCW 4 would consult, also one whose folder is not there, and stops with the same B20 as the first lookup. One function decides for both (`_clash`).
- **The entry this run writes** (`_refuses`): where TCW 4 reads the migrated project's manifest before the one that disagrees, and the run writes an entry there that agrees with the search, there is nothing to choose. The run writes that entry also where the search from the migrated project finds the folder, because a manifest says otherwise.
- **A question that TCW 4 does not ask** (`_stops`): the project stays where the search found it, whether the manifest that disagrees was read before or after. This changes a rule of TCW-261, which stopped the run when it needed such a project: TCW 4 accepts the result, since the run writes an entry. Withdrawing the answer would let the next project that names it decide.
- **The project's own parents are asked first** (`_walk`), as TCW 4 walks up before it reads a child. So an ancestor's question is answered by the manifests that TCW 4 had read when it asked (`_read_then`), and an answer from a manifest stands, since TCW 4 compares only what its search found.
- **A project that an `extends` names** gets an entry of its own when no parent passes it on already, and that entry counts like one that `projects:` names (`_extended_anew`).
- **An ancestor's question that a child's manifest answers** is compared again as a search's answer is, since TCW 4 has not read the child when it asks.
- A question is kept by the project's ID, the asking project's ID and its folder (`_question`). A conflict that only another copy of the asking project meets does not stop the run unless the project is needed. A project is read in the folder where it was placed (`_read_at`).
- Of several manifests that name one folder, B20 names the first by path.

## Abstraction litmus test

No operation is added or changed. `tcw migrate` converts files of a repository.

## Use cases

- **UC-3, UC-4, S-4, S-9:** a family migrated one project at a time, with two copies of a related project on the machine, such as a second clone. The run gives one answer for it, whatever the order of the entries.

Nothing changes in a family with one copy of each project.

## Acceptance criteria

1. The layout above stops with B20 in both orders, and goes through in both once `four`'s manifest has an entry for `one`.
2. The same where the other manifest names a folder that is not there.
3. Where the migrated project itself has an entry that agrees with the search and is read first, the run goes through in both orders.
4. Of the 2,000 families, the order decides only where it did in TCW 3, or which of two copies a line names.
5. Each family whose result changes from going through to stopping is one that TCW 4 refuses. Where one now goes through that stopped before, TCW 4 accepts the result, or refuses it for a conflict named under Non-goals.
6. Every other test of `tcw migrate` passes, except two that fixed the old behavior: `test_an_answer_is_kept_once_given`, whose result TCW 4 refuses, and one case of `test_an_ancestor_s_child_that_the_run_does_not_need_stops_nothing`, which stopped a run whose result TCW 4 accepts.

## Risks

- Runs that went through now stop. TCW 4 refused their result before.
- The lookup reads the configuration of projects placed but not yet read. These are few, and each is read once.
