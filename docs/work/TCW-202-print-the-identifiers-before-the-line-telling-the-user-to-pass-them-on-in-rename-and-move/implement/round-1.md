# Implement round 1

## What was done, step by step

**Step 1 — tests written first (AC 1, 2, 5).** Added
`test_the_closing_line_follows_the_identifiers` to `tests/work/test_move.py`
(`work rename` of the `demo` epic, three `old -> new` lines) and
`test_the_closing_line_follows_the_json` to `tests/test_tree_move.py`
(`taxonomy rename invoice bill --json`). Each one runs `python -m tcw.cli` as a
separate process, with standard error sent into the same pipe as standard
output. Before the fix, both failed at the assertion on the last line, which
is the defect itself:

- `assert 'demo.work/20.../2026-10-22-q' == 'references i...tifiers above'`:
  the last line was the third identifier, and the closing line came before all
  three.
- `assert '}' == 'references i...tifiers above'`: the last line was the end of
  the JSON object.

**Step 2 — the fix (AC 1-4).** In `tcw/move.py`, the tidy step of
`move_object` now writes the identifiers (or the `--json` object) first, then
calls `sys.stdout.flush()`, then writes `OTHER_PROJECTS` to standard error. The
module docstring's step 3 now ends with "then the closing line". No text
changed and nothing was added to either stream. As a check on spec D2, I
applied the reordering *without* the flush first: both new tests still failed,
with the same two messages, because the pipe held standard output back. With
the flush added, they pass. `tests/work/test_move.py`,
`tests/test_tree_move.py`, `tests/test_record_layout_move.py` and
`tests/work/jira/test_jira_write.py` pass unchanged (143 passed), including
`test_ac11_a_rename_carries_the_nested_items` and `test_ac11_json` (AC 3, 4).
Commit `4aae3f10`.

**Step 3 — guide samples (AC 6).** I made two fresh copies of
`examples/unary/bookshelf`, each made a git repository with one commit. In the
first I ran `tcw taxonomy rename loan/due-date return-date` and
`tcw capabilities move lending/fines --into catalogue`, and in the second
`tcw work rename 2026-12-10-reserve-a-book hold-a-book`, each with `2>&1` and
using the worktree's `tcw`. I pasted the output into
`docs/guide/taxonomy-and-capabilities.md` and `docs/guide/work.md`. The only
difference from the old blocks is that the closing line moved below the
`old -> new` lines; nothing else changed (the `wrote` lines are unchanged).
The prose after the work sample is left as it was. `tests/test_doc_samples.py`:
19 passed.

**Step 4 — documentation entries.** Each entry from `tcw work docs` was
evaluated:

- `docs/changelogs/upcoming/<folder>.md`: fires; written (`## Fixed`).
- `docs/release-notes/upcoming/<folder>.md`: fires; written (`## Fixes`).
- `docs/guide/<topic>.md`: fires; handled in Step 3.
- `README.md`, `examples/<setup>/README.md`, `skills/<component>/SKILL.md`:
  do not fire. `grep -rln "identifiers above" README.md examples skills docs`
  outside `docs/work` finds only the two guides.
- `docs/guide/jira.md`, `skills/configure/references/<document>.md`,
  `docs/development/use-cases.md`, `CONTRIBUTING.md`,
  `docs/development/documentation.md`: do not fire, for the reasons the plan
  gives (no ticket, key, setup, workflow or layout change).

`tests/test_documentation_layout.py`: 14 passed.

**Verification by eye.** I ran `tcw taxonomy rename loan/due-date
return-date` in a fresh copy of the example under a pseudo-terminal (a
simulated terminal, made with Python's `pty`, because `script -q /dev/null`
failed with no terminal attached to this session). The output was the `moved`
line, then the identifier, then the closing line. With standard error sent to
`/dev/null`, `tcw work rename 2026-12-10-reserve-a-book hold-a-book` printed
only the two `old -> new` lines.

## Test result

The full suite, run as CI runs it (bare `pytest` from the worktree root, with
the worktree's virtual environment first on `PATH`), just now:
`9289 passed, 115 skipped in 1245.67s`.

## What the plan or spec got wrong

Nothing in the design. One detail of the Verification section did not work
here: `script -q /dev/null <command>` fails without a terminal
(`tcgetattr/ioctl: Operation not supported on socket`), so I used a Python
pseudo-terminal instead to get the same check. The plan's prediction that the
`wrote`/`rewrote` lines might have drifted since TCW-192 did not happen: the
re-captured samples differ from the old ones only in the order of the lines.

## Records changed

None. `capabilities.yaml` declares empty lists, and no taxonomy or capability
record changed.

## Rejections answered

None; this is the first round.

## Autonomous decisions

- **Question:** Do the new tests use the item's own subprocess call or a
  shared helper? **Options:** add a helper to `tests/objectcli.py`; inline
  `subprocess.run` in each test. **Choice:** inline. **Why:** there are only
  two tests, the plan shows the inline call, and the in-process fixture
  deliberately keeps the streams apart.
- **Question:** How do I check the terminal case when `script` cannot run?
  **Options:** skip it; use a Python pseudo-terminal. **Choice:** a
  pseudo-terminal. **Why:** it gives the command a real terminal, which is
  what the plan's check needs.
- The spec and plan contain no separate list of autonomous decisions to copy
  here. The spec's own choices (D1: reorder rather than reword to "below";
  D2: flush standard output only, with no handling for a failed flush) were
  followed as written.
