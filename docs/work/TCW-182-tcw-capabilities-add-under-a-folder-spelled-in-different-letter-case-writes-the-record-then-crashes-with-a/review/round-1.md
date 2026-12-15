---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`), not the agent that wrote the code, over branch `fix/TCW-182` against main. Recorded by the coordinating session of the autonomous bug run on 2026-12-15.

## Checks run for this round

- **Suite, as CI runs it:** `.venv/bin/pytest -q` from the worktree root: `9297 passed, 115 skipped in 2149.89s`, exit 0. Also `-k "move or rename"`: 647 passed, 6 skipped.
- **Documentation entries** (`tcw work docs`, read entry by entry; the `documentation-sync` skill itself was not invoked by a subagent): fired and answered: release notes, changelog, and the guide (`docs/guide/linking-and-validation.md`). Not fired: skills, configure references, README, examples, use-cases.
- **Linux:** not run. The decision reads the folder listing, so Linux gives the same answers; only the old behaviour differed there (it made a second folder instead of crashing). The branch is not on origin, so no CI run exists yet; the plan's step to read one is unmet until it is pushed.

## Acceptance criteria

- **AC 1–7 — met.** `tests/test_add_letter_case.py`, one test per criterion, each asserting exit 3, empty standard output, no traceback and an unchanged `docs/` tree. QA scenarios 1–4 re-run by hand: `add auth/login` beside `Auth` exit 3 naming `Auth`; `add AUTH` exit 3 "differs only in letter case from Auth"; `add Auth/login` exit 0 and `show` finds it; `add Login --parent Auth` exit 3; `taxonomy add refunds` beside `Refunds` exit 3; nothing else on disk afterwards.
- **AC 8 — met.** Two tests in `tests/serve/test_records.py`: HTTP 409, code `refused`, the message, the tree unchanged.
- **AC 9 — met.** No move test changed; `spelled_part`'s three messages (`tcw/object_folders.py:158`) match the lines removed from `tcw/move.py` word for word.
- **AC 10 — met.** The tests do not depend on the disk's letter-case behaviour.
- Both `add` methods refuse before writing (`tcw/store/fs.py:2648` and `:3267`), after `_inside` and `_within_store`. No import loop.
- The implementer's replacement for the plan's step-3 test (a hand-made `Auth/X` with `add x --parent Auth`) proves the same claim: a walk started anywhere but the parent's folder would not produce the asserted message.

## Capability records

`add-a-capability` and `add-a-term` both now state the refusal and match the code.

## Findings

None that need action. Harmless: an exactly named file as the last part still gets the older "already exists" message.

## Autonomous decisions

- Verdict recorded by the coordinating session on the reviewer's recommendation, in the requester's absence (autonomous run authorised by Brian on 2026-12-15). No finding rejected.
