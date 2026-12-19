# Spec — Say once, for all the files, which git rule would ignore them

## Capability changes

None: no record describes these words.

## Problem

`tcw migrate` refuses to run while git would ignore a file it is to write (B18, `ignored_blockers`, `tcw/migrate/plan.py:374`). It prints the rule and the advice again for each file. Reproduced with two taxonomy entries and three rules: six lines that differ only in the file, and `add the line '!/.tcw/'` twice. A project with 200 records gets hundreds.

## Goals

- One line for each rule, naming every file it would ignore and every line to add.

## Non-goals

- Other blockers.
- Suggesting a shorter pattern than the ones suggested today: each is known to work.

## Design

`ignored_blockers` collects the files under their rule (the file it is in, the line and the pattern) and makes one `Blocker` for each. `where` lists the files, "a, b and c". The lines to add are those of each file, each once, in the order found: a folder's line comes before those inside it, as today. A file for which no line works keeps "change that rule so git does not ignore it", and is grouped apart from those that have a line.

## Abstraction litmus test

No new operation: the text of a report.

## Use cases

- **S-9 (upgrades), S-11 (version control):** a move from 3.x in a repository that ignores all but what it names.

## Acceptance criteria

1. Two files ignored by one rule and settled by one line: one `B18` line that names both and the line to add once.
2. Files ignored by one rule that each need a line of their own: one `B18` line with every line to add, and with them added the run passes.
3. Two rules: two `B18` lines.
4. One file: the words are today's.

## Risks

A very long line in a project with many records. It replaces as many lines as it names files.
