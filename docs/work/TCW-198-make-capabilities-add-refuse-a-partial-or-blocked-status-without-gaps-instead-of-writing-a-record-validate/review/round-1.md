---
verdict: accepted
judges: 2
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`), not the agent that wrote the code, over branch `fix/TCW-198` against main, judging implement round 1. Implement round 2, written after it by the coordinating session, adds only the abstract store's declaration of `allow_incomplete` and a docstring sentence, as this review asked; the coordinating session checked it (touched tests pass) and records the verdict against it. Recorded on 2026-12-15.

## Checks run for this round

- **Suite, as CI runs it:** the coordinating session's run from the worktree root after the code commit: `9312 passed, 115 skipped in 1419.99s`, no failures; the reviewer confirmed only the round was committed after it. Round 2's declaration-only change was checked with the touched files (`170 passed, 9 skipped`) and the guards (`26 passed`).
- The reviewer ran the touched test files plus `test_overrides_by_path.py` and `test_plugin_manifests.py`: `303 passed, 9 skipped`. `tcw validate`: 0 errors, 0 warnings.
- **Documentation entries** (`tcw work docs`, read entry by entry; the `documentation-sync` skill itself was not invoked by a subagent): changelog, release notes, `docs/guide/taxonomy-and-capabilities.md`, both skill files and the capability record updated; README, example READMEs (none show `add --status Partial/Blocked`), configuration and Jira entries correctly untouched.

## Acceptance criteria

All 15 met, each run by the reviewer with the worktree's `tcw` in a fresh project:

1–2. `add … --status Partial` / `Blocked` without the field: exit 2, nothing on standard output, the message names the field and `--field`, and no folder is left.
3–5. With `--field "Gaps=…"` / `"Blocked by=…"`: written, and `validate` exits 0.
6–7. A dangling `Blocked by` and an empty `Gaps=` are refused with nothing written.
8. `--field Status=…` works; `--status` together with `--field Status=…` is refused as given twice.
9. A plain `add` and each `--status` write the same status as before.
10. `--field` keys are validated by the same helper `set` uses.
11. `validate`'s findings text unchanged (built by the same `status_requirement_problems`).
12–15. The web route test, `--help`, the skills and record, and the store's default-on refusal.

The only callers of the store's `add` are the command (check on) and the web create route (`allow_incomplete=True`, with a comment); nothing in migrate, seeding or import calls it, and the setup skill seeds through the command.

## Findings

- Folded in (implement round 2): the abstract `CapabilitiesStore.add` did not declare `allow_incomplete`.
- Cosmetic, not changed: in the spec, criterion 15 comes before 13 and 14.
- Not confirmed by the reviewer: the implement round's account of tests failing first and the web opt-out mutation check (the implementer's).

## Autonomous decisions

- Verdict recorded by the coordinating session on the reviewer's recommendation, in the requester's absence (autonomous run authorised by Brian on 2026-12-15), against implement round 2 since round 2 changed only a declaration. No finding rejected.
