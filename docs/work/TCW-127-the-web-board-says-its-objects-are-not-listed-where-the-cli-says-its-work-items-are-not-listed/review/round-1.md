---
verdict: accepted
judges: 1
---

# Review round 1 — Say what an unavailable project leaves out in the CLI's words

**Who reviewed.** A separate read-only agent that did not write the code read the change at `51da8f69b` against the spec, ran the page's tests and the end-to-end suite in its own clone, and broke the code in 24 places. It recommended accepting this item, with one finding in a comment. The session that wrote the code wrote this round and ran the long suites. After the fixes a second one read `977ec8af6` and `702d03460` and recommended accepting both.

## Acceptance criteria

Tests are in `web/client/src/ui/app.test.tsx`.

1. Met: `TCW-127 C1`, on the three pages. The reviewer compared the words with `tcw/tree_scope.py` and `tcw/work/cli.py`.
2. Met: only a test that checks their absence still holds the old words.
3. Met: an older test fails when that notice changes.

## Records

`capabilities.yaml` is empty, and no record quotes these words.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- **`documentation-sync`** was run over the whole difference of the branch. Its triggers fire for the web viewer guide, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** A code comment had been cut off from the function it describes.
