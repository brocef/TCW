---
verdict: accepted
judges: 1
---

# Review round 1 — Let the end-to-end tests run only against the server they started

**Who reviewed.** A separate read-only agent that did not write the code read the change at `51da8f69b` against the spec, ran the page's tests and the end-to-end suite in its own clone, and broke the code in 24 places. It recommended rejecting this item for one fault, the first under Findings, which is mended in `977ec8af6`. The session that wrote the code wrote this round and ran the long suites. After the fixes a second one read `977ec8af6` and `702d03460` and recommended accepting both.

## Acceptance criteria

1. Met: two whole suites at the same time, with other programs answering on the three ports. Those received no request.
2. Met: `web/e2e/server.spec.ts` holds `127.0.0.1:1` as sample text, and no server has a fixed port.
3. Met, by `web/e2e/server.spec.ts`, now also in real use: see Findings.
4. Met: the same two suites.

## Records

`capabilities.yaml` is empty: this is about the project's own tests.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- **`documentation-sync`** was run over the whole difference of the branch. Its triggers fire for the changelog, and all are updated.

## Findings

- **Accepted, mended.** The helper waited 30 seconds for an address, as long as Playwright gives a hook. So Playwright ended the hook first, the server was never stopped and its error text was lost. The limit is now 15 seconds, and a test compares it with Playwright's.
- **Not acted on.** Two breakages of the helper that no test catches: an address with other text before it on its line, and `exit` in place of `close`, which depends on timing.
