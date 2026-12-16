---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`) that did not write the code, on fix/TCW-155 at fcff5dbb (made from main at 60b93866, which has not moved). Recorded by the coordinating session of the autonomous bug run on 2026-12-16.

## Checks run for this round

- Touched Python test files (`test_ids`, `test_run_in_folder`, `test_store_addresses`, `test_tree_move`, `test_validate`, `test_rewrite`): `283 passed, 11 skipped`.
- `pnpm test`: 19 files, 324 tests passed. `pnpm lint`, `pnpm exec tsc --noEmit`, `pnpm check:build`: exit 0, tree clean afterwards.
- Tests failing before the fix: a throwaway copy with `tcw/ids.py` and `tcw/validate.py` from 60b93866 (the tests confirmed to load the copy's code): `17 failed, 249 passed` — exactly the new tests.
- Full suite: relied on the run of the committed code (`9739 passed, 118 skipped`, no failures). It started about 01:48:34; the last code and documentation commit is 89d03212 at 01:48:30, and only the round file came after it.
- By hand in a scratch project: QA scenarios 1, 3 and 6.

## Acceptance criteria

1-9 all met: validate reads an upper-case-scheme link (and ignores one in code); a move rewrites one in lower case and leaves unrelated links as written; `show`, `-C`, a store location and `--into` read the scheme in any case; upper case after the scheme is still refused; a 3.x address with an upper-case scheme is still reported as 3.x; the web app resolves an upper-case link and greys out a dead one; the removed test lines are only the old refusals; `check:build` passes.

## What the reviewer checked beyond the criteria

- Every place outside `tcw/migrate/` that reads a `tcw://` address goes through `has_scheme` and `parse_address` (the `-C` option, store locations, config, move, ownership, validate, refs, the serve route `/api/resolve`); `_LINK_RE` is the only Markdown link reader, and the rewrite uses it. The `tcw project new` path check already ignored case. In the web client both selections use `tcwAnchors`; the editor's typed-link suggestions are still lower case only, which the spec puts out of scope. Nothing missed.
- Only the scheme ignores case: `tcw:/x`, `TCW:x`, `TCW:/x`, `tcw//x` and a full-width scheme are refused as before.
- The guide sentence the implementer changed ("TCW changes such a link only when a rename or move changes the identifier it names") is accurate.
- `capabilities.yaml` and the changed capability record agree with the code; the three guides are accurate. The documentation entries were checked by hand against `tcw work docs`: the guide entry fired and is done, changelog and release-notes entries are present, and skills, configure references, README and examples say nothing about the scheme's case.

## Findings

Belongs to this change:
- QA plan scenario 4 now says to run from inside `p`: `tcw -C tcw://p.path/` fails from the folder above in either case (unchanged behaviour). Corrected by the coordinating session in this round's commit (wording only).
- Noted, not added: no test pins that a move leaves an unrelated `TCW://` link alone, or one that already names the new object; both checked by hand.

Needs a separate change (filed): validate now reports `[x](TCW://T/x)` as a 3.x reference and says to run `tcw migrate`, but migrate's 3.x link reader matches only lower case, so it would not convert that link. Rare (3.x never read `TCW://`), and the spec puts migrate out of scope.

Out of scope by the spec, not filed: the editor's typed-link suggestions read the scheme in lower case only.

## Autonomous decisions

- Accepted on the reviewer's recommendation, with the migrate mismatch filed rather than fixed here, because the spec places `tcw/migrate/` out of scope.
