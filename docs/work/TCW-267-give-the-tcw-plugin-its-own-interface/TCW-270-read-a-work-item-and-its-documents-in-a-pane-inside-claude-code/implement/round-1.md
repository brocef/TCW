# Implement round 1

The work is on branch `tcw-270-mod`, at `3b3db8964`, in the worktree
`.worktrees/tcw-270-mod`. It is not merged into `main`. Two subagents built it at the same
time, one for steps 1 to 4 and one for steps 5 to 9. The lead session merged their
branches, did steps 10 and 11, and made the checks marked "lead" below. This is the first
round, so it answers no rejection.

## What was done, by plan step

1. **List of an item's files** (`b13030380`): moved to `tcw/work/files.py`. The web app
   calls it and adds only `revision`.
2. **`documents`** in `tcw work show --json` (`f5261a749`). Added while building:
   `author-name` on each comment (`07588816c`), since `author` is an account ID in Jira.
   After one failed lookup no more names are asked for (`e046118b6`).
3. **`tcw work path`** answers from the work folder, and has `--list` (`10e076960`).
4. **`key`** in the item's record (`dd41848d3`), with the web app rebuilt.
5. **The empty mod**, two settings, `scripts/test_mod.py` and a CI job (`bba65bd66`). The
   script fails on type errors, which Claude Code gives only as warnings (`006a76388`).
6. **Reading through `tcw`** (`62b975814`).
7. **The command and the pane** (`0a2ad5843`). The pane joins lines that were wrapped by
   hand (`714fe181f`), which the plan did not foresee.
8. **The picker** (`68e5b4852`).
9. **Titles and links in replies** (`02d72b6df`). Kept, since criteria 7 and 8 hold.
10. **Records**: Feature `claude-code-interface`; capabilities
    `plugin/read-an-item-inside-claude-code` and `plugin/turn-the-interface-off`, both
    Supported; `work/read-a-work-item` changed.
11. **Documentation**: below.

## Test results

- `python scripts/run_tests.py -j 4` on the final commit: 11650 passed, 201 skipped in 414 s, in 36 parts, 4 at a time
- `python3 scripts/test_mod.py`: validation passed, 158 passed, 0 failed.
- `tcw validate`: 0 errors.
- Affected Python tests on 3.11, before the merge: 3836 passed, 3 skipped.
- `pnpm test`: 415 passed; `pnpm typecheck` and `pnpm check:build` passed, before the merge.
- Windows was not run.

The CLI's new tests were each seen to fail first. Both builders also broke the code on
purpose, about 55 times in all. Six of the mod's breaks got past a test at first; the tests
were strengthened until each was caught.

## Criteria

Seen in real sessions of Claude Code 2.1.356 in a simulated terminal, with a stand-in for
`tcw` unless noted. "Before the last fix" means before a fix that acts only on 2.1.299,
and before the pane joined wrapped lines.

| #   | Holds | How it was seen                                                                                    |
| --- | ----- | -------------------------------------------------------------------------------------------------- |
| 1   | yes   | 2.1.117, 2.1.207, 2.1.286 and 2.1.356: both hooks ran, no error. Before the last fix                |
| 2   | yes   | Codex 0.179: the start hook ran with no warning. Before the last fix                                |
| 3   | yes   | Setting off, and no project: no command, no `tcw`. Under `claude -p` the command is a unit test's  |
| 4   | yes   | By keyboard at 80x24 and 160x50. Lead: item and spec opened with the real `tcw`                    |
| 5   | yes   | Both sizes. Lead: also with the real `tcw`                                                         |
| 6   | yes   | Both sizes                                                                                         |
| 7   | yes   | Both sizes. Several copied lines each gain two leading spaces, which the criterion does not cover   |
| 8   | yes   | A terminal not on the list, and the setting off                                                    |
| 9   | yes   | `tests/work/test_item_files.py`, both backends and two repositories                                |
| 10  | yes   | Tests. Lead: 217 items here, each with its key; text output equal to 4.4.2's for this item          |
| 11  | yes   | Tests. Lead: with the network blocked, `--list` exits 0 and the spec opens in the pane              |
| 12  | yes   | 608 idle seconds without a call, then `r` made one. Before the last fix                            |
| 13  | yes   | Real `tcw` 4.4.2, and none                                                                        |
| 14  | yes   | A document of 171,000 characters, read to its last line at both sizes                               |
| 15  | yes   | `scripts/test_mod.py` and `tests/test_plugin_manifests.py`                                         |

Not seen: the desktop app and VS Code, which only unit tests cover, so the plan's one
check of criterion 4 in the desktop app is still to do; and iTerm2, Ghostty, Kitty, WezTerm
and VS Code's terminal themselves, which were imitated by their environment variables.

## What the spec and plan got wrong

- **The oldest Claude Code that works is 2.1.299,** not 2.1.287. Older ones refuse a mod
  that passes `$` to another file. The spec, TCW-267's criterion 10 and the QA plan are
  corrected.
- **A setting's name may not hold a hyphen,** so it is `titles_in_replies`.
- **Comments named nobody** in Jira mode, hence `author-name`. That changes an older rule,
  that `show --json` holds IDs and no names, and the two tests that stated it.
- **Documents wrapped by hand** read badly in a narrow pane.
- **Step 1** said the functions take the enabled and external stages. The layout holds both.
- **Step 7** said to open the pane beside the chat and ask again. It decides from the
  window's width instead.
- **Rule 6 did not say** that 2.1.299 shows no links, as it gives the mod no way to learn
  the terminal.
- **`tcw work path`** no longer notices a deleted ticket or an unreadable state file, when
  the item's folder exists. That follows from rule 7, which did not say so.

## Documentation entries

- **Updated:** `README.md`, `CONTRIBUTING.md`, `docs/guide/jira.md`, the guides
  `ai-harness.md`, `work.md` and `cli.md`, `skills/work/references/commands.md`, and this
  item's release-notes and changelog files.
- **Not needed:** `docs/development/documentation.md` (no new kind of Markdown file),
  `examples/` (no README shows changed output), `skills/configure/` (no TCW key changed),
  and `docs/development/use-cases.md` (its S-8 sentence on `tcw work path` is now true).
