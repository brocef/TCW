# Plan — Order and limit the output of the commands that list entities

Implements `../spec/spec.md`, revised on 2026-12-22.

## Step 1 — Sorting and limiting, by themselves

`tcw/work/order.py` (D1, D2) and `tcw/limit.py` (D4 to D6), new, with `tests/work/test_order.py` and `tests/test_limit.py`. Neither reads a file.

## Step 2 — The commands

`tcw/work/cli.py`, `tcw/tree_scope.py` (`print_rows`), `tcw/taxonomy/cli.py`, `tcw/capabilities/cli.py`. `tests/test_list_options.py`, new, for the criteria through the command line; `tests/work/jira/test_jira_read.py` for criterion 8.

## Documentation Sync

- `docs/guide/cli.md` and `docs/guide/work.md`, `docs/guide/taxonomy-and-capabilities.md`, `docs/guide/jira.md` [Guide-Topic-Change, Jira-Change].
- `skills/work/SKILL.md` [Skill-Driven-Component] only if it tells an agent how to read a long board.
- The capability records.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change].

## Verification

By hand in this repository, whose board is long and in Jira, and in `examples/complex`. The suite on macOS, on Windows and in CI.
