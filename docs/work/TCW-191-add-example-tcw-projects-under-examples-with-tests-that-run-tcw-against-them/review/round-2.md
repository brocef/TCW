---
verdict: rejected
judges: 2
---

# Review round 2

Reviewed by a separate read-only `tcw:reviewer` agent that did not write the
code, scoped to whether `implement/round-2.md` answers `review/round-1.md`.
The dispatching session checked both defects below against the repository
and wrote this round.

**Checks run.** The reviewer ran `pytest -q tests/test_examples.py
tests/test_documented_cli_surface.py tests/test_committed_paths.py
tests/test_repo_lifecycle.py` from the repository root: 784 passed. The full
suite is recorded in the next accepted round.

## Round 1's eight fixes

1. `test_31`: **answered**; it asserts the "belongs to project 'shop'"
   message.
2. `test_02`: **answered**. Removing renew's `parent:` line now fails it at
   the `parent:` assertion.
3. `test_20`: **answered**.
4. `test_13` and `test_25`: **answered**. A copy in which `payments` is
   found again fails `test_25` on "1 unresolved". `test_25` does not check
   the exit code, as `test_13` does.
5. Row 34: **partly answered.** The three commands run as described, and the
   records-check recipe works. But `examples/unary/README.md:248-249` calls
   "qa is none, not accepted" the completion check's own message. It comes
   from the direction check (`tcw/work/advance.py:141`), which runs before
   any gate; the completion gate says "completion gate: …"
   (`tcw/work/gates.py:259`). No command run in place shows either built-in
   gate refusing, and the README names the message it does show wrongly.
6. Changelog: **answered.**
7. Row 24: **answered.** The description matches the real warning, checked in
   a copy.
8. README accuracy: **partly answered.** Rows 3-4, the `--handoff` sentence
   and row 26 are right. Row 8 (`examples/unary/README.md:164-166`) says the
   example leaves out `docs/changelog.md`, but
   `examples/unary/bookshelf/docs/changelog.md` is committed; only
   `README.md` is absent.

## What implement must do

1. Row 34: name each message by the check that gives it, and give a
   recipe, for a copy, that shows the completion gate refusing.
2. Row 8: say only `README.md` is left out.
3. Optional: `test_25` asserts the exit code.

## Needs a separate change

None.
