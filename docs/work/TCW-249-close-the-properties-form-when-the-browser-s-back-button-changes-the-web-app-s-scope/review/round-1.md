---
verdict: accepted
judges: 1
---

# Review round 1 — Close the properties form when the browser's Back button changes the web app's scope

**Who reviewed.** A separate read-only agent that did not write the code read the change at `51da8f69b` against the spec, ran the page's tests and the end-to-end suite in its own clone, and broke the code in 24 places. It recommended accepting this item, with four findings. The session that wrote the code wrote this round and ran the long suites. After the fixes a second one read `977ec8af6` and `702d03460` and recommended accepting both.

## Acceptance criteria

Tests are in `web/client/src/ui/app.test.tsx`.

1. Met: `TCW-249 C1`.
2. Met: both tests `TCW-249 C2`. The second, for a typed comment, was added for a finding.
3. Met: both tests `TCW-249 C3`.
4. Met: `TCW-249 C4`.
5. Met: `TCW-249 C5`.
6. Met, with the two older tests that TCW-126 and TCW-127 changed, as their rounds say.
7. Met: both tests `TCW-249 C7`.
8. Met: the three tests `TCW-249 C8`. The second was added for a finding, and failed before the fix.

## Records

`capabilities.yaml` is empty, and the reviewer agrees: the `web` record already promises what browser history does.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10226 passed, 199 skipped`, none failed, at `82ad53026`, which holds all twelve items of this batch. The files were split over eight `pytest` commands run at the same time.
- **`documentation-sync`** was run over the whole difference of the branch. Its triggers fire for the web viewer guide, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** After two quick saves of an entry, an older read could put the first save's text back. A save now drops a read under way (D4).
- **Accepted, mended.** A comment typed before a move across a scope stayed on the page without its unsaved mark, so the next move lost it without a question. The text now goes with the mark (D2). The scope control had the same defect.
- **Accepted, mended.** The web viewer guide said that Back and Forward ask only when they leave the page.
- **Accepted, mended.** Two sentences out of place, one in the spec and one in a code comment.
- **Accepted.** Two of the breakages that no test caught now have a check: the unsaved mark after a scope change, and the `blocks` of a saved item.
- **Not acted on.** Breakages that a second check also guards, such as a saved record stored on whatever page is shown.
- **Second review, accepted, mended.** The key that clears the declaration's draft had no test.
- **Second review, rejected.** A comment refused after the scope changed shows no error. TCW-245 decided this: a save refused after its page was left is silent, since the user agreed to leave.
- **Filed as TCW-253:** three cases where the page and its address disagree after a form closes, or after a late save. They have one cause, and the address a new entry's form should have is a question of its own.
