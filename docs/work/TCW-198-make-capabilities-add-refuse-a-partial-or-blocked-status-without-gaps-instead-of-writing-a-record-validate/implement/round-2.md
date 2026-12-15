# Implement round 2

Written by the coordinating session of the autonomous bug run on 2026-12-15, folding in the one small point the review raised.

## What changed

- `tcw/store/base.py`: the abstract `CapabilitiesStore.add` now declares `allow_incomplete: bool = False`, as `FsCapabilitiesStore.add` already did, and its docstring says that a status whose required field is missing is refused unless `allow_incomplete` is true, which only a caller that saves and reports the finding itself passes (the web create route). Before, a caller written against the abstract store would not have seen the argument or the refusal. No behaviour changed.

## Checks

- The files the change touches, plus the source and wording guards: `170 passed, 9 skipped` and `26 passed`.
- No test compares the abstract and filesystem signatures; the change is a declaration and a docstring, so the full suite from round 1 (`9312 passed, 115 skipped`) was not rerun.

## Autonomous decisions

- Fold the abstract signature in rather than file it / decided without consulting, under the standing rule that small follow-ups found at review are fixed in the item; not significant.
