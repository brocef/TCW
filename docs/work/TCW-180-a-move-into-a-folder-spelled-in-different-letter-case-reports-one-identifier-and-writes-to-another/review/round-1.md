---
verdict: accepted
judges: 1
---

# Review — round 1

Reviewed by a read-only reviewer agent that did not write the code (against
the spec, plan, `capabilities.yaml` and a70fb5d8), then by an adversarial
reviewer over the combined change of TCW-180 and TCW-181. The author of this
round did not write the code either. Fixes from both reviews landed in
5ec73d65, 32ce15c3 and c4dc6845 before this verdict.

## Checks run for this verdict

- Bare `pytest` from the repository root, as CI runs it, on 32ce15c3 (the
  final code; c4dc6845 after it changed only a guide line and a skill
  reference): `8554 passed, 115 skipped in 1162.54s (0:19:22)`.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `documentation-sync`: run by each implementer at the end of implement, and
  re-evaluated here after the review fixes. Fired and answered: both items'
  upcoming changelog and release-notes entries (updated for every review
  fix), `docs/guide/work.md` and `skills/work/references/commands.md`
  (TCW-180, now also naming the file-destination refusal),
  `docs/guide/configuration.md` and `skills/configure/references/work.md`
  (TCW-181). README, the Jira guide and `docs/use-cases.md` do not fire.
- The three move test files on a case-sensitive APFS disk image, on the
  final code: 125 passed; with the old `tcw/move.py`, the 11 new tests of
  the original change failed.

## Acceptance criteria

1. Met: capabilities, `--into` a folder in other case is refused, exit 3, the exact message, nothing written (`test_into_a_folder_spelled_in_other_letter_case_is_refused`); by hand with `tcw://`, full identifiers, trailing slash and nested parts.
2. Met: taxonomy, four cases, including the message not naming the typed path.
3. Met: work, three cases, including `archive` for `Archive`.
4. Met: Jira, no ticket is changed (`test_into_a_folder_spelled_in_other_letter_case_sets_no_ticket`).
5. Met: none of the new tests probes the disk or skips; they pass on macOS's disk and on a case-sensitive disk image.
6. Met: correctly spelled moves, moves that make new folders, rename and the reserved-name refusals behave as before.
7. Met: the new tests fail against the old code (checked on both kinds of disk).

## Records

`work/move-a-work-item` gains one sentence; the taxonomy and capabilities
move records defer to it. Accurate.

## Findings, and what was done

1. Accepted and fixed (5ec73d65), from the first review: `tcw work move
   <an item's old path> --top` said "is already at the top" (TCW-144's
   words) and `--into` said "already exists", exit 3, for an item no
   longer at that path. Now not found, exit 4, checked right after the
   lookup. Test added; it failed before.
2. Accepted and fixed (32ce15c3), from the adversarial review: `--into` a
   path that is a file of exactly that name rewrote references, then failed
   at the folder move and advised running the same command again, which
   failed the same way. Now refused, exit 3, before anything is written.
   Test added; it failed before.
3. Accepted and fixed (32ce15c3), from the adversarial review: the new
   not-found check used the disk's own lookup, so an item named with its
   folder in other letter case got "run the same command again" on macOS
   and a different message on Linux. It now reads the folder listings and
   names the folder's spelling, the same on both. Test added; it failed
   before.
4. Not taken up: the guide's "a folder typed in other letter case" does not
   say a case-variant file is refused too; the message itself says so.
5. Not taken up: a lower-case tracker-key-shaped `--into` (`tcw-1`) is
   not resolved as a key; older behaviour, unchanged here.
