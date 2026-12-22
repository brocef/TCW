# Implement round 3

Answers `review/round-2.md`, which rejected round 2. Three commits on branch
`tcw-270-mod`: `e7924729b` for findings 1 to 7, `632c9ffc2` and `66c8935a0` for finding 8
and for three faults found while checking the oldest supported Claude Code. Everything else in
rounds 1 and 2 stands. The lead session made the fixes itself.

## The review's findings

- **1 to 4, `hooks/mod/mentions.ts`.** The scheme of a web address is at most 31 characters,
  in place of the lookbehind. `<a>`, `<code>`, `<pre>` and `<kbd>` have separate patterns. A
  line that gives a link's address must hold one address and at most a title, outside code.
  The picker counts IDs in HTML code.
- **5 and 7, `hooks/mod/reading.ts`.** An answer older than the last read asked for is
  dropped, and a mod that starts forgets that something was being read.
- **6, `hooks/mod/picker.tsx`.** The noted texts are forgotten at `session.end`. Claude Code
  2.1.299 accepts that event.
- **8.** Rule 6 of the spec and the description of `plugin/read-an-item-inside-claude-code`
  name the exception.

## Three faults that no review had found

1. **After `/clear` or `/resume` the mod had no list of items.** The picker said "Reading the
   project's items…" for good, and replies got no titles. Claude Code empties what the mod
   kept and raises no `session.start`. The next message, or the command, now has the list
   read again; a read that failed is not repeated at each message. The event `session.load`
   would fit better, but 2.1.299 does not know it and refuses the whole mod.
2. **From 2.1.299 to 2.1.336 the pane was empty wherever it had 14 rows or more,** so always
   beside the chat. Those versions refuse a part that scrolls by itself. The mod now asks for
   one from 2.1.337 on; before that the whole pane scrolls.
3. **Before 2.1.334 the key `w` was offered and did nothing,** since a pane cannot take the
   whole window there. From 2.1.330 to 2.1.333 it also held the keyboard, so Enter did not
   choose an item. It is no longer offered in those versions.

Each has tests that fail without the fix: eight new ones in `picker.test.ts` and
`pane.test.ts`, and one existing test now names its version.

## Test results

- `python scripts/run_tests.py -j 10`: 11650 passed, 201 skipped in 286 s, in 94 parts, 10 at a time.
- `python3 scripts/test_mod.py`: validation passed, 179 passed, 0 failed.
- Real sessions in a simulated terminal, with a stand-in for the model and for `tcw`. Titles,
  the picker, opening an item, going back, scrolling and opening a document were walked
  through at 100 and 130 columns in 2.1.299 and 2.1.356, with nothing refused. The final code
  was also opened at 100 columns in 2.1.325, 2.1.330, 2.1.333, 2.1.334 and 2.1.337.
- `/clear` was tried in 2.1.299 and 2.1.356, and `/resume` in both.
- Not run: Windows, Python 3.11 since the merge, the desktop app, VS Code, a real iTerm2, and
  the `pnpm` checks, since nothing they cover has changed since round 2.

## Known, and left as it is

- A pane left open during `/clear` says "Nothing to show." until an item is opened.

## What earlier rounds got wrong

- Round 1 called 2.1.299 the oldest version that works. The mod loaded there, but its pane
  was empty at most sizes.

## Records and documentation entries

The capability's description names the exception of finding 8. The `documentation-sync` skill
was invoked over the whole change. It called for the limits of older versions in
`docs/guide/ai-harness.md`, which are written. The changelog and release notes describe the
feature as a whole and need no change, as none of these faults was released.
