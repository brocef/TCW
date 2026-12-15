---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`), not the agent that wrote the code, over branch `fix/TCW-159` against main. Recorded by the coordinating session of the autonomous bug run on 2026-12-15.

## Checks run for this round

- **Suite, as CI runs it:** `.venv/bin/pytest -q -rf -p no:cacheprovider` from the worktree root: `9353 passed, 118 skipped in 1454.01s`, exit 0, no failures.
- **Documentation entries** (`tcw work docs`, read entry by entry; the `documentation-sync` skill itself was not invoked by a subagent): release notes, changelog, `docs/guide/linking-and-validation.md`, `docs/development/use-cases.md` (S-8) and the migration guide are updated; no skill, README or example mentions this advice.

## Acceptance criteria

All 16 are met by `tests/migrate/test_stale_progress_advice.py`. AC 16 as written in the spec is wrong for writes made in phase A (a re-run does not repeat phase A); the implementer's fifth advice kind, "written", is correct and safe there and was followed by hand to exit 0. What migrate refuses and writes is unchanged; validate repeats migrate's advice word for word. Hands-on: a real project interrupted mid-migration, a file edited, the "before" advice followed literally: exit 0 with the edit kept.

## Why rejected

**The "new" advice is false in the most common case.** When the run has already written a file whose 3.x input it has since deleted (phase C: write `tcw-capability.yaml`, then delete `meta.yaml`) and the person edits the written file, the advice says to remove it and run again, "which writes it". The re-run instead refuses again at the deleted `meta.yaml`, then asks for `meta.yaml` from version control or a copy, and with neither says "stop here". Nothing is lost, but the advice is untrue, and a person without a commit is stuck, though the progress record holds the written text and putting that back would finish in one round. Editing a migrated record after a stop is the likeliest edit there is.

## What implement must do

1. In `advice`, when a Write is reported at its own path and its `reads` no longer match on disk, give the "written" advice (the text that step wrote, named by its write path and phase), not "new". Add a test of this case that follows the advice to exit 0.
2. Fold in: the REAPPLY text and the guide's step 4 say the kept copy "is in the old format / 3.x format", which is false for "new", "written" and "moved" — say it only where true.
3. Fold in: for a move with both places gone, the "before" advice should also name the new place the person deleted, so the deletion is re-applied afterwards.
4. Fold in: NONE says the record holds "only digests of the files"; say "of the files the run read", as the guide does.
5. Weak point to soften if cheap: the record stores the written text as a YAML string, so copying it out by hand is error-prone (a mistake only causes another refusal). Consider saying how to get the exact text out.

Correct the spec's AC 16 to say a phase-A first write gets the "written" advice.

## Autonomous decisions

- Rejected on the reviewer's recommendation; the defect belongs to this change. Recorded by the coordinating session in the requester's absence (autonomous run authorised by Brian on 2026-12-15).
