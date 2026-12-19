# Spec — Check the whole tracked tree, ledgers included, for removed skill names

## Capability changes

None. Only tests change.

## Problem

Checked on 2026-12-18, on `main`.

The request was written against `tests/test_skill_lifecycle_parity.py`, which the 3.0 work deleted. What it says of that file's walk over the disk is settled: no test walks the whole repository with a list of folders to skip any more. Two parts are left.

1. **Nothing keeps a removed skill or command name out of most live files.** 40 such names are gone from `skills/` and `commands/`. `tests/test_shipped_text.py` looks for three of them, in the shipped skills and prompts only. The ledgers, `AGENTS.md`, `CLAUDE.md`, `agents/`, `hooks/`, `scripts/`, `evals/` and the guides are not checked. A scan of every tracked file finds none today.
2. **Three tests each read a skill's front matter themselves:** `tests/test_plugin_manifests.py`, `tests/test_documentation_sync_wiring.py` and `tests/test_dynamic_skill_marker.py`. The list of removed skills is also written more than once, in `tests/test_eval_coverage.py` and `tests/test_shipped_text.py`.

## Goals

- A test fails when a live tracked file names a removed skill or command, with or without a slash before it.
- One reader of a skill's front matter, and one list of removed names, for all tests.

## Non-goals

- Names of removed `tcw` subcommands and options, which `tests/doc_vocabulary.py` has.
- Changing any text outside `tests/`.

## Design

1. **The names** are a table in `tests/removed_names.py`. They are not read from git's history: CI has a shallow copy, without it.
2. **The files** are what `git ls-files` lists, without the archives: `docs/work/`, `docs/changelogs/`, `docs/release-notes/`, `docs/development/history/` and `docs/upgrading/`, which describe what was.
3. **A match** is the whole name, so `tcw-work-item` is not `tcw-work`, and not a state file's name, such as `tcw-taxonomy.yaml`. What a `tcw://` address holds is none either, so a link in a ledger is not reported. A folder of `skills/` or `commands/` is one: a path to it is a dead link.
4. **Where a name is meant,** the test lists the file and the name with the reason: the code that tells a user what became of `post-mortem`, and the tests about removed names. An entry of that list that matches nothing fails, so the list cannot outlive its reason.
5. **The front matter** is read by one function in a module of `tests/`, the strict one of `test_plugin_manifests.py`.

## Abstraction litmus test

No new operation.

## Use cases

None. Nothing that a project using TCW sees is changed.

## Acceptance criteria

1. The test passes on the tree as it is.
2. It fails, naming the file and the line, for `/tcw-audit-work-backlog` and for `tcw-audit-work-backlog` put into a ledger's description, `AGENTS.md` or a script.
3. It does not fail for `tcw-taxonomy.yaml`, `tcw-work-item`, or a `tcw://` link.
4. An exemption that matches nothing fails.
5. No skill that exists is in the table.
6. Only one function in `tests/` reads a skill's front matter, and the removed skills are written once.

## Risks

A later skill may take an old name again. Criterion 5 then fails and says to take the name out of the table.
