---
verdict: accepted
judges: 2
---

# Review round 2 — Report a ledger kept in an unfetched repository as unresolved in every tcw validate case

**Who reviewed.** The agent that reviewed TCW-252, 254 and 255 read the first part of this correction and recommended rejecting it for the first two findings. A second agent read the fixes and also recommended rejecting, for the two findings marked "second review". A third read the fixes for those (`a537489c1..de6d5623a`), found each of them right, and recommended rejecting for one older gap, marked "third review". It said that it would accept with that settled. A fourth read the fix for it (`dfa4b1b4c`), without running anything, and recommended accepting; its two findings are marked "last reading". The session that wrote the code wrote this round.

## Acceptance criteria

Those of round 1 hold; the tests are the same. What was wrong is that they held on Python 3.14 alone. The tests of a path that may not be read now also run with the answers of Python 3.11 and 3.12 imitated, and were run on 3.12 itself.

## Records

`tcw.capabilities/cli/validate-a-project` also says that a default store that may not be read is an error.

## This repository's two rules

- **Bare `pytest`, as CI runs it:** `10347 passed, 199 skipped, 1 failed` at `de6d5623a`, on Python 3.14, the files split over eight `pytest` commands run at the same time. The one failure was `tests/test_no_node.py`, whose list of functions that may say "node" lacked a new one; it was added in `277e57ac8`, which changes that test file alone, and the file passes. The fixes after it (`dfa4b1b4c`) were tested with the 126 test files that use the changed code or read TCW's source, all passing. CI ran the whole suite on what was merged, `5a51bec77`, on Python 3.11 and 3.14: passed, both jobs and the web build (run 50423220824).
- **`documentation-sync`** was run over the whole difference. Its triggers fire for the linking guide, the changelog and the release note, and all are updated.

## Findings

- **Accepted, mended.** On Python 3.12 a closed `docs/` and a `checkout` inside a closed folder still ended the run with "Permission denied".
- **Accepted, mended here.** Answering "not there" for a closed `docs/` hides it: on 3.14 `tcw validate` found nothing wrong. It is now an error, and `tcw project convert-records` refuses.
- **Accepted, mended (second review).** Only a closed `docs/` was reported, not a closed `docs/<component>` inside it; and `tcw project convert-records` then converted one store and left the closed one in the old layout.
- **Accepted, mended (second review).** Two more tests of a location raised on Python 3.12: for a store path in a linked worktree, and in `tcw project provision --dry-run`.
- **Accepted, mended (third review).** A malformed `repository` beside a `path` into a project that is not here still ended the run with one line, for all three stores, though the changelog said otherwise.
- **Accepted, mended here though small and separate (third review).** Beside a closed taxonomy, a capability's `Subject` was called a dangling reference; and a taxonomy folder that can be listed and not entered still stopped Python 3.12.
- **Left as it is (third review).** Four guards that only matter on Python 3.11 and 3.12 have no test of their own; the linked-worktree one was checked by hand.
- **Accepted, filed as TCW-256 (last reading).** A closed folder inside a store that can itself be read is passed over without a word by `tcw project convert-records`, `move` and `rm`, as it was on Python 3.14 before; 3.11 and 3.12 stopped there.
- **Accepted, filed with it (last reading).** Why a closed taxonomy cannot be read is said twice when `taxonomy.path` holds `..` or a symbolic link and a capability names a Subject. The changelog's "a note says that they were not checked" does not hold in that case, nor in a check of one capability, which reports it as an error.
- **Accepted as a limit.** `tcw capabilities list` with `docs/` closed says that there is no store here, as it did on 3.14.
