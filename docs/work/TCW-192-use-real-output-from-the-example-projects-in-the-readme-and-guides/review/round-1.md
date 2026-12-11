---
verdict: accepted
judges: 1
---

# Review round 1

This was a multi review with three parts:

- a separate, read-only adversarial reviewer agent, which did not write the code;
- Codex, in a read-only sandbox (confirmed in its session header);
- the local model `bllm`, given three slices, each checked before it ran.

The lead session wrote this file from the reviewer's report. The review covered branch `impl-192` at `efda86e8` (9 commits) and ended DONE, with three small fixes owed. The lead made them after the review (below). All three reviews produced usable output.

## Checks run for this round

- **Every sample re-run (AC-3).** The reviewer re-ran all 32 marked blocks, not only ten. Each ran in a fresh copy of its setup, made the way `copy_setup` makes one, with `TCW_NO_PERSONAL_CONFIG=1` and `PYTHONUNBUFFERED=1`, the branch's `tcw`, empty standard input, and the root written as `<clone>`.
  - 30 of 32 are byte-identical. C6 and W3 differ only in comment timestamps written at run time, which AC-3 allows.
  - The re-runs cover all three setups, folder moves (C2, C5, F4, M5, M6, M7), `--json` (C3, C4, C5, F6, T10) and refusals (M9 and W6 exit 3, F4 and M7 exit 7, M5 and T8 exit 1). Every exit code matches the prose.
  - The item-folder dates matched only because the captures were made today. TCW-193 must treat those dates as varying.
- **Blocks that stay (AC-2).** All 79 unmarked fenced blocks in `README.md` and `docs/guide/*.md` are byte-identical to `main`. The blocks that disappeared are exactly the 32 "convert" rows.
- **Nothing shortened (AC-4).** The only ellipses inside marked blocks (M9's refusal, and `…or take a photo` in T6) are real output, reproduced by the re-run.
- **Privacy (AC-9).** No real absolute path and no real name appear anywhere in the diff.
- **Tests that must be able to fail.** The reviewer broke each of the following in a scratch copy, and the right test failed every time:
  - a wrong flag in a `$ tcw` line;
  - a `text` fence after a marker;
  - `/Users/` inside a block;
  - a marker naming a folder that is not a project;
  - check 4 removed;
  - the `$ ` handling and the pipe handling in `_invocations` turned off.
- **Merging with TCW-195.** `git merge-tree` merges `impl-195` and `impl-192` cleanly in both orders. The documentation tests on the merged tree gave 1,368 passed and 4 skipped.
- **Suite.** The full suite comes from implement round 1: bare `pytest` at `efda86e8`, 9131 passed, 115 skipped.

## Acceptance criteria

At `efda86e8`, every criterion was met except these:

- **AC-5** was not met: four introductions (C4, M7, M10, T7) did not link their setup's README, and M7 did not name its project. Fixed below.
- **AC-10** has one departure: `tests/doc_vocabulary.py` changed, as implement round 1 explains.
- **AC-11** was not re-run by the reviewer; it relies on implement round 1.

The reviewer accepted all five departures in implement round 1:

- the vocabulary scan now matches whole words only, and tests pin both directions;
- check 3 also accepts a `$ printf … | tcw` line, which C6 and C7 need. The spec's Design 5 still says "starting `$ tcw `", so this round records the divergence;
- T5 renames `loan/due-date`;
- indented samples are not read by the check that documented commands exist. That was already so before this change;
- the message order in `rename` and `move` is left unchanged; TCW-202 now covers it.

`capabilities.yaml` is empty, which is right: no record or behavior of TCW changes.

## Fixed after this review (commit `acd94c50`)

1. **The remedy after F4** (`docs/guide/configuration.md`). The sentence after F4's real message said "`tcw project provision lib` … as the message says". The real message says something different, and `lib` was an old made-up name. It now names the manifest remedy the message gives, and `recipes`.
2. **AC-5.** Four introductions now link their setup's README:
   - C4 in `cli.md`;
   - M7 in `multi-repo.md`, which now also names `recipes-mobile`;
   - M10 in `multi-repo.md`;
   - T7 in `taxonomy-and-capabilities.md`.
3. **A marker written slightly wrong** (for example, with a trailing space) used to escape every check, so the block silently stopped being a sample. `sample_problems` now reports any line that mentions `tcw-example` without matching the exact marker. A new test pins this. Turning the check off makes that test fail.

The documentation tests (`test_doc_samples`, `test_documented_cli_surface`, `test_examples`, `test_docs_describe_3_0`, `test_docs_describe_4_0`, `test_possessive_wording`, `test_doc_vocabulary`) give 1,334 passed.

## Needs a separate change

- The message order in `rename` and `move`: TCW-202.
- Indented samples inside list items are not read by the check that documented commands exist. That was already so before this change. Better taken up with TCW-203 or TCW-193.
- In a block with no `$ ` lines, an output line starting `tcw ` is read as a command. Also already so before this change.
