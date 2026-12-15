# Spec — Print the identifiers before the line telling the user to pass them on, in rename and move

Written from the newest "Proposed request wording" comment on the ticket
(2026-12-15), which the requester authorised working from.

## Capability changes

None. No capability record describes the order of the lines a rename or move
prints: `tcw.capabilities/work/rename-a-work-item`,
`tcw.capabilities/work/move-a-work-item`,
`tcw.capabilities/taxonomy/rename-or-move-a-term` and
`tcw.capabilities/capabilities/rename-or-move-a-capability` say only that the
command prints one `<old> -> <new>` line per identifier (or `--json`), lists
mentions on standard error, and that references in other projects are left
for `tcw validate` there. All of that stays true. No taxonomy term changes.
`capabilities.yaml` declares empty lists.

## Reproduction

Run on 2026-12-15 with the checkout at `90ce0fb3` (`tcw 4.3.0`, imported from
this checkout), Python 3.14, macOS, in a copy of `examples/unary/bookshelf`
made a git repository.

In a terminal (`script -q /dev/null` gives the command a terminal, as a person
at a prompt would have):

```
$ tcw taxonomy rename loan/due-date return-date
moved docs/taxonomy/loan/due-date to docs/taxonomy/loan/return-date
references in other projects are not rewritten; tcw validate there reports them: pass on the identifiers above
bookshelf.taxonomy/loan/due-date -> bookshelf.taxonomy/loan/return-date
```

With both streams sent into one pipe:

```
$ tcw capabilities move lending/fines --into catalogue 2>&1 | cat
moved docs/capabilities/lending/fines to docs/capabilities/catalogue/fines
references in other projects are not rewritten; tcw validate there reports them: pass on the identifiers above
bookshelf.capabilities/lending/fines -> bookshelf.capabilities/catalogue/fines
```

Both times the line telling the reader to "pass on the identifiers above"
comes before the only identifier line. What should happen: the
`old -> new` lines come first and the closing line last.

## Problem

`move_object` in `tcw/move.py` is the one implementation behind
`tcw work rename`, `tcw work move`, `tcw taxonomy rename|move` and
`tcw capabilities rename|move` (module docstring, `tcw/move.py:1-16`). Its
last step, "tidy and report" (`tcw/move.py:459-483`), prints in this order:

1. the removed empty folders, the mention lines and the parent warning, to
   standard error (`tcw/move.py:460-476`);
2. the closing line `OTHER_PROJECTS` (text at `tcw/move.py:37-39`), to
   standard error (`tcw/move.py:477`);
3. the identifiers, to standard output: one `old -> new` line each
   (`tcw/move.py:481-482`), or with `--json` one JSON object
   (`tcw/move.py:478-479`).

So the closing line is written before what it calls "the identifiers above".
In a terminal both streams appear in the order they were written, so the
reader sees the instruction before the identifiers it names.

A second, smaller part of the same defect: Python holds back standard output
when it is not a terminal (it is "block-buffered": written out in large
pieces, or when the program ends), while standard error is written out at
every line. So when a caller sends both streams into the same pipe or file
(`2>&1 | less`, `> log 2>&1`), the standard output lines land after every
standard error line however the code orders its `print` calls. Reordering the
calls alone fixes the terminal and leaves the pipe backwards; standard output
must also be pushed out ("flushed") before the closing line is written.

The user guides now show this output word for word, so the backwards order is
also in the documentation: `docs/guide/taxonomy-and-capabilities.md:454-464`
(one sample block holding two commands, a `taxonomy rename` and a
`capabilities move`) and `docs/guide/work.md:511-520` (one `work rename`),
each marked `<!-- tcw-example: unary/bookshelf -->`. The prose after the
work sample quotes the closing line (`docs/guide/work.md:522-524`); its words
do not change. Nothing re-runs those samples
automatically: `tests/test_doc_samples.py` checks only their shape (its
docstring, lines 1-14), so they must be captured again by hand.

**The sweep.** Searching `tcw/` for messages that say "above" or "below" of
other output (`grep -rn '\babove\b\|\bbelow\b' tcw --include=*.py`) finds one
other instance of the same defect, outside this item's commands:
`tcw validate` prints the note "taxonomy and capabilities checks skipped: a
YAML problem above stops them" (`tcw/validate.py:694-695`) to standard error
at `tcw/cli.py:332-333`, before `_report` prints the findings, including that
YAML problem, to standard output (`tcw/cli.py:339`, `tcw/cli.py:364-375`).
Checked in a terminal on the same copy with a broken taxonomy file: the note
is the first line and the YAML error follows it. The other hits are code
comments, or "below"/"above" describing folders, not lines of output. The
validate note is left out of this item (Non-goals) and reported for a
separate item, because the request names rename and move only.

## Goals

1. After a successful rename or move, in every namespace, the closing line is
   the last line written, after every `old -> new` line, or after the
   `--json` object.
2. That order holds both in a terminal and when standard output and standard
   error go to the same pipe or file.
3. Standard output carries exactly what it carries today, byte for byte, and
   standard error carries the same lines as today; only the moment the
   closing line is written changes.
4. The guide samples of rename and move (three commands, in two blocks) show the new order, captured again by running the
   commands.

## Non-goals

- The mention lines' absolute paths (`tcw/rewrite.py:567`): that is TCW-138.
  See "Coordination with TCW-138" under Design.
- Rewording the closing line or any other line of rename or move output,
  including changing "above" to "below".
- Moving any line from one stream to the other.
- The validate note "a YAML problem above stops them" found by the sweep
  (`tcw/validate.py:694-695`, `tcw/cli.py:332-333`), and the general question
  of `tcw validate`'s findings landing after its closing count when both
  streams share a pipe. Both are reported for a separate item.
- What other projects do with the identifiers once they are passed on.
- A rename or move that stops part way: it prints no identifiers and no
  closing line (`_stopped`, `tcw/move.py:456-457`; `OTHER_PROJECTS` is used
  only at line 477), so nothing there refers to lines that are not shown.

## Design

**D1. Print the identifiers, then the closing line.** In the tidy step of
`move_object` (`tcw/move.py:477-482`), the `old -> new` lines (or the
`--json` object) are written to standard output first; then standard output
is flushed; then `OTHER_PROJECTS` is written to standard error. The lines
before it (removed folders, mentions, the parent warning) keep their place,
before the identifiers. The text of every line is unchanged.

Resulting order on a terminal:

```
moved docs/taxonomy/loan/due-date to docs/taxonomy/loan/return-date
bookshelf.taxonomy/loan/due-date -> bookshelf.taxonomy/loan/return-date
references in other projects are not rewritten; tcw validate there reports them: pass on the identifiers above
```

Chosen over rewording the line to "the identifiers below" (the request's
alternative), because the request asks for "the identifiers first, then the
closing line", and a closing line that comes before the output it closes no
longer closes anything.

**D2. Flush standard output before the closing line.** Standard error is
written out at every line in Python 3.9 and later (it is "line-buffered"
whether or not it is a terminal), so flushing standard output just before
writing the closing line is enough for the two streams to land in written
order in a shared pipe or file. Nothing else is flushed. If the flush itself
fails (standard output closed early, as in `tcw ... | head -0`), the error
reaches the caller as it would at exit today; no handling is added.

**D3. Scripts see no change.** A script that reads standard output gets the
same bytes: the same `old -> new` lines or the same JSON object, since nothing
is added to or removed from standard output. A script that reads standard
error alone gets the same lines in the same order, because the closing line
was already the last line written to standard error and still is. Exit codes
are unchanged. Only a reader of both streams together sees a different order,
which is the fix.

**D4. The guide samples are captured again.** The three commands in the two
sample blocks named under Problem are re-run in a fresh copy of `examples/unary/bookshelf` (made a git
repository, as the reproduction did) with both streams merged, and pasted in
place. Only the order of the last two lines of each command's output is
expected to change. If a re-run shows any other difference, that difference
comes from some other change since TCW-192 captured them; the sample is still
replaced with what `tcw` prints now, and the difference is named in the
implement round so review can check it.

**Coordination with TCW-138.** TCW-138 (stage `request`) changes the mention
lines from absolute to relative paths, in `mentions()` at
`tcw/rewrite.py:548-568`. This item changes only the order of two blocks in
`tcw/move.py:477-482`. They change different files and different lines, and
neither depends on the other, so they need no ordering and no blocker. They
meet in one place only: a guide sample that shows a mention line would need
capturing again after each. None of the three sampled commands shows one today
(checked: their output holds no `not rewritten` line other than the closing
line), so doing them together saves nothing now. Whichever lands second
re-checks the samples; this item's plan says so.

## Abstraction litmus test

No operation is added or changed. The change is the order in which one
command writes its own output; no backend operation, store operation or data
format is touched, and it behaves the same for the files backend and the Jira
backend, because the printing happens after the backend's `move` returns
(`tcw/move.py:452-457`).

## Use cases

The change touches one dimension: what a command prints, and in what order.

- **UC-1 A single project in its own repository**: the reader of a rename or
  move sees the identifiers, then the instruction to pass them on. No new
  configuration, output or time (checklist 8).
- **UC-2 A library other projects read; UC-3 a monorepo; UC-4 many
  repositories and a planning workspace; UC-7 a public library read by
  private projects**: these are the setups where "pass on the identifiers"
  matters, because other projects hold references the command does not
  rewrite. The identifiers and the closing line are the same as today; they
  now read in the right order. The command still changes only the active
  project's objects (checklist 2) and reads no other project to print this.
- **UC-5 One Jira project shared by several TCW projects; S-3 which backend**:
  the same in both backends; the order is decided after the backend's move
  has returned.
- **S-6 Unattended and automated runs**: scripts read standard output and
  the exit code; both are unchanged (D3). A log that captures both streams
  together now shows the closing line last, as a terminal does.
- **S-8 Partial failure**: a move that stops part way prints neither the
  identifiers nor the closing line, as today.
- **S-9 Upgrades**: no file format or key changes.
- **UC-6, UC-8, S-1, S-2, S-4, S-5, S-7, S-10, S-11**: not touched. No
  project is located, no harness feature is involved, no configuration is
  read, and nothing about who runs the command changes.

Checklist: 1 no change to where it looks; 2 no change to what it touches;
3 no cross-project reads; 4 no operation, same in both backends; 5 nothing
assumes a person beyond what the output already did; 6 no harness feature;
7 a stop prints as today; 8 costs a single project nothing; 9 no format
change; 10 the tests below run the command as a separate process with both
streams in one pipe, which is the situation the defect shows in.

## Acceptance criteria

1. **Plain output, merged streams.** In a project with an item that has a
   nested item, `python -m tcw.cli work rename <item> <new-words>` run as a
   separate process, with standard output and standard error sent into one
   pipe, exits 0, and in its combined output: the last line is exactly the
   `OTHER_PROJECTS` text; every `old -> new` line comes before it; and no
   standard error line other than the closing line comes after the first
   `old -> new` line.
2. **`--json`, merged streams.** The same for `python -m tcw.cli taxonomy
   rename <term> <new-last-part> --json` (or `move ... --json`): the combined
   output is the JSON object followed by the closing line as the last line,
   and the lines before the closing line, taken from the first line of the
   JSON object, parse as JSON with a `moved` list.
3. **Standard output unchanged.** With the streams captured separately, the
   standard output of `tcw work rename` and `tcw work rename --json` is
   exactly what it is at `90ce0fb3` for the same project: the existing tests
   `test_ac11_a_rename_carries_the_nested_items` and `test_ac11_json` in
   `tests/work/test_move.py` pass unchanged.
4. **Standard error unchanged apart from timing.** With the streams captured
   separately, standard error holds the same lines in the same order as at
   `90ce0fb3`, the closing line still last.
5. **The tests of criteria 1 and 2 fail on `90ce0fb3`.** Run against the
   code before the fix, both fail on the position of the closing line.
6. **Guide samples.** In `docs/guide/taxonomy-and-capabilities.md` (the
   block at line 454, two commands) and `docs/guide/work.md` (the block at
   line 511, one command), under the
   `<!-- tcw-example: unary/bookshelf -->` markers, each command's output ends
   with its `old -> new` lines followed by the closing line, and matches what
   the command prints at the fix's commit in a fresh copy of
   `examples/unary/bookshelf` with both streams merged.
   `tests/test_doc_samples.py` passes.
7. **The full suite passes** as CI runs it (bare `pytest`).

## Risks

- **A test or tool that reads both streams together and expects the old
  order.** Searched: no test in `tests/` merges the two streams for rename or
  move (the in-process `tcw` fixture, `tests/objectcli.py:39-49`, captures
  them apart). Outside this repository the order of two streams is not
  something a script can rely on, since it already depended on buffering.
- **The flush raising on a closed standard output.** As today at exit; D2
  adds no handling and changes no exit code a script sees in practice.
- **A guide sample re-capture picking up unrelated changes.** D4 says what to
  do: replace it with current output and name the difference.

## Notes

- Found by TCW-192 (implement round 1, departures list,
  `docs/work/TCW-192-.../implement/round-1.md:189`).
- The validate note found by the sweep should become its own item: "`tcw
  validate` says 'a YAML problem above stops them' before printing that
  problem". The same flush question applies to `tcw validate`'s closing count
  (`tcw/cli.py:373-374`), which lands before the findings when both streams
  share a pipe.
