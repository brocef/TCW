# Implement round 2

Answers `review/round-1.md`, which rejected round 1. The fixes are in one commit,
`97e475b9d`, on branch `tcw-270-mod`. Everything else in round 1 stands. The lead session
made the fixes itself.

## What was done, by finding

1. **Requests and comments keep their lines.** `words` in `hooks/mod/texts.ts` no longer joins
   them; only documents are joined. A request that was wrapped by hand therefore breaks where
   its author broke it. The test in `pane.test.ts` that asserted the joining now asserts that
   the lines stay.
2. **`key` is named** in `skills/configure/references/work.md` and `docs/guide/cli.md`.
3. **Both patterns are fixed.** 100,000 characters without a break are read in 4 ms; the new
   test took 816 ms before the fix. The `tcw` command pattern was slow in Node and not in the
   engine Claude Code runs a mod in, so its new test passed before the fix too. The pattern
   no longer has two ways to match an option.
4. **A link whose address stands on a later line is left alone,** and so is text in `<code>`,
   `<pre>` and `<kbd>`. Both have tests that failed first.
5. **The comment in `terminals.ts`** says that the terminals were imitated.

**Not changed:** an ID in a code block that is indented under a list item, without a fence,
still gets a title. The review called it rare. Telling it from the item's second paragraph
needs the exact indentation rules of Markdown, and a mistake there would lose titles in
ordinary lists.

## Test results

- `python scripts/run_tests.py -j 4`: 11650 passed, 201 skipped in 416 s.
- `python3 scripts/test_mod.py`: validation passed, 163 passed, 0 failed.
- `pnpm test`: 415 passed. `pnpm typecheck` and `pnpm check:build` passed. These ran on the
  merged code for the first time.
- Not run: Windows, and Python 3.11 since the merge.

## What the spec, the plan or round 1 got wrong

- Round 1 called joining wrapped lines right for every text. It is right only for Markdown
  files, since Jira's text reaches the pane without its marks.
- Round 1 said `skills/configure/` needed no change. It did.
- The spec says text in code is left alone. The case under "Not changed" is an exception.

## Records and documentation entries

No record changed in this round. The `documentation-sync` skill was invoked over the whole
change. Beyond the two documents above, it called for nothing that round 1 had not done.
