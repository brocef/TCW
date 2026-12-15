# Plan — Print the identifiers before the line telling the user to pass them on, in rename and move

Implements [the spec](../spec/spec.md). Four steps: the tests that fail
first, the fix, the guide samples, then the documentation entries. The suite
passes after every step except Step 1, which adds tests that are meant to fail
until Step 2 and is committed together with Step 2.

No dependency on another item, so no blocker is recorded. TCW-138 changes
different lines (`tcw/rewrite.py:548-568`); whichever of the two lands second
re-checks the guide samples of Step 3 (spec, "Coordination with TCW-138").

## Step 1 — Tests that show the order, written first (AC 1, 2, 5)

**Changes** `tests/work/test_move.py` and `tests/test_tree_move.py`.

The in-process `tcw` fixture (`tests/objectcli.py:39-49`) captures the two
streams apart, so it cannot see their order. Each new test runs the command
as a separate process, with standard output sent to a pipe and standard error
sent into the same pipe:

```python
subprocess.run([sys.executable, "-m", "tcw.cli", *argv], cwd=root,
               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
               text=True, timeout=120)
```

as `tests/test_override_letter_case.py:104` already does with
`python -m tcw.cli`. A pipe makes Python hold standard output back, which is
the situation in which reordering the calls alone is not enough (spec D2), so
these tests check both the order and the flush.

- In `tests/work/test_move.py`, add
  `test_the_closing_line_follows_the_identifiers` using the `demo` fixture
  (an epic with two nested items, so three `old -> new` lines): run
  `work rename <EPIC> new-words`; assert exit 0; split the combined output
  into lines; assert the last line equals `tcw.move.OTHER_PROJECTS`; assert
  the three lines of `three_lines()` appear, in that order, before it; and
  assert that every line after the first `old -> new` line is either an
  `old -> new` line or the closing line (AC 1).
- In `tests/test_tree_move.py`, add
  `test_the_closing_line_follows_the_json` using the module's `taxonomy`
  fixture (`make_taxonomy`, `tests/test_tree_move.py:29-50`): run `taxonomy rename invoice bill --json`;
  assert exit 0; assert the last line equals `OTHER_PROJECTS`; find the line
  where the JSON object starts (the first line that is `{`), join it and the
  lines after it up to, not including, the last line, and assert they parse
  with `json.loads` to an object whose `moved` list has an entry with
  `from` `demo.taxonomy/invoice` (AC 2).

**Done when** both tests fail on the current code, each at the assertion on
the last line (AC 5). Record the two failure messages in the implement
round. If either passes before the fix, the test is not observing the order:
stop and rework it before going on.

## Step 2 — Print the identifiers, flush, then the closing line (AC 1-4)

**Changes** `tcw/move.py`, the tidy step of `move_object` (lines 477-482
today).

Move `_stderr(OTHER_PROJECTS)` from before the output block to after it, with
a flush of standard output between:

```python
    if as_json:
        print_json(None, {"moved": [{"from": str(a), "to": str(b)} for a, b in moved]})
    else:
        for old, new in moved:
            print(f"{old} -> {new}")
    # The closing line names "the identifiers above", so it is written after
    # them; standard output is pushed out first, because a pipe holds it back
    # and the closing line would otherwise land before it (TCW-202).
    sys.stdout.flush()
    _stderr(OTHER_PROJECTS)
    return codes.OK
```

No other line moves, no text changes, and nothing is added to either stream.
Update the module docstring's step 3 (`tcw/move.py:10-12`), "the tidy step:
empty folders removed, mentions listed, and the changed identifiers printed",
to end "...the changed identifiers printed, then the closing line".

**Done when** the two Step 1 tests pass, and `tests/work/test_move.py`,
`tests/test_tree_move.py`, `tests/test_record_layout_move.py` and
`tests/work/jira/test_jira_write.py` pass unchanged, which covers AC 3 (the
standard output tests `test_ac11_a_rename_carries_the_nested_items` and
`test_ac11_json` are not edited) and AC 4 (the closing line was already last
on standard error, and every existing check of standard error still holds).
Commit Steps 1 and 2 together.

## Step 3 — Capture the guide samples again (AC 6)

**Changes** `docs/guide/taxonomy-and-capabilities.md` (the block after the
marker at line 454) and `docs/guide/work.md` (the block after the marker at
line 511).

1. Copy `examples/unary/bookshelf` to a scratch folder, `git init` it, and
   commit everything, as the spec's Reproduction did.
2. From that folder, with this checkout's `tcw`, run with both streams
   merged (`2>&1`): `tcw taxonomy rename loan/due-date return-date`, then
   `tcw capabilities move lending/fines --into catalogue`.
3. Make a fresh copy the same way and run
   `tcw work rename 2026-12-10-reserve-a-book hold-a-book 2>&1` (a fresh copy,
   because each block was captured from an unchanged example).
4. Replace each command's output in the two blocks with what was printed,
   keeping the `$ ` command lines and the markers as they are.
5. Compare the old and new blocks. The expected difference is that the
   closing line and the `old -> new` lines swap places. Any other difference
   (for example, `wrote` against `rewrote` at the start of the work sample's
   first lines) comes from some other change since TCW-192 captured them:
   keep the current output and name each such difference in the implement
   round (spec D4).

The prose after the work sample (`docs/guide/work.md:522-524`) quotes the
closing line's words, which do not change; leave it.

**Done when** `pytest tests/test_doc_samples.py` passes and each block ends,
per command, with its `old -> new` lines followed by the closing line.

## Step 4 — Documentation Sync

Evaluate every entry from `tcw work docs`; invoke the `documentation-sync`
skill to do it. Expected outcome per entry:

- `docs/changelogs/upcoming/<folder>.md` — **fires** (Any-Code-Change).
  Create
  `docs/changelogs/upcoming/TCW-202-print-the-identifiers-before-the-line-telling-the-user-to-pass-them-on-in-rename-and-move.md`
  with a `## Fixed` entry: rename and move (`tcw work`, `tcw taxonomy`,
  `tcw capabilities`) now write the `old -> new` lines, or the `--json`
  object, before the closing "pass on the identifiers above" line, and flush
  standard output before it, so the order holds in a shared pipe; standard
  output's content is unchanged.
- `docs/release-notes/upcoming/<folder>.md` — **fires** (Public-API: what a
  command shows). Create the file of the same name with a `## Fixes` entry in
  plain words: after a rename or move, the line asking you to pass on "the
  identifiers above" now comes after those identifiers; scripts that read
  the command's results see no change.
- `docs/guide/<topic>.md` — **fires** (Guide-Topic-Change); done in Step 3.
- `README.md` — does not fire: it shows no rename or move output
  (`grep -n "identifiers above" README.md` finds nothing).
- `examples/<setup>/README.md` — does not fire: no example README shows this
  output (`grep -rn "identifiers above" examples` finds nothing).
- `skills/<component>/SKILL.md` — does not fire: what an agent must do with a
  rename or move does not change, and no skill quotes the output
  (`grep -rn "identifiers above" skills` finds nothing).
- `docs/guide/jira.md` — does not fire: nothing a command does to a ticket
  changes.
- `skills/configure/references/<document>.md` — does not fire: no key
  changes.
- `docs/development/use-cases.md` — does not fire: no setup behaves
  differently beyond the order of two lines, and no setup was found that it
  does not describe.
- `CONTRIBUTING.md`, `docs/development/documentation.md` — do not fire: no
  workflow or documentation layout changes.

**Done when** both entry files exist, and `pytest tests/test_documentation_layout.py`
passes.

## Verification

- **The full suite as CI runs it:** bare `pytest` from the repository root
  (AC 7).
- **By eye, in a real terminal** (the tests use a pipe, not a terminal): in a
  fresh copy of `examples/unary/bookshelf`, run
  `tcw taxonomy rename loan/due-date return-date` at a prompt and confirm the
  identifier line comes before the closing line. `script -q /dev/null <command>`
  gives a terminal when no interactive one is to hand.
- **Standard output alone:** in another fresh copy, run
  `tcw work rename 2026-12-10-reserve-a-book hold-a-book 2>/dev/null` and
  confirm it prints only the two `old -> new` lines, exactly as before.
- **Not checked by any test:** the flush on a closed standard output (spec,
  Risks); nothing is added for it, so there is nothing to verify beyond the
  suite.
