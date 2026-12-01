---
verdict: accepted
judges: 1
---

# Review — round 1

Reviewed by a read-only reviewer agent that did not write the code (against
the spec, plan, `capabilities.yaml` and f04009f3), which recommended
rejecting it for one defect, then by an adversarial reviewer over the
combined change of TCW-180 and TCW-181. The defect and the adversarial
findings that belong here were fixed in 82cd2443 and 32ce15c3 before this
verdict.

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
- The item's signal tests (`tests/test_interrupt.py`,
  `tests/work/test_generate_sigterm.py`, `tests/test_generate_hook.py`,
  `tests/serve/test_process.py`) on the final code: 49 passed, three times
  in a row, and 23 passed run as a background job of a non-interactive shell.

## Acceptance criteria

1. Met: SIGTERM to `tcw` alone and to its group while a `generate` hook runs: return code -15, nothing printed, the hook gone.
2. Met: a caller's handler that raises gets the signal after the hook is killed, and is restored.
3. Met: a caller's handler that returns gets a `GenerateError` naming SIGTERM.
4. Met: an ignored SIGTERM stays ignored.
5. Met: a call from another thread runs as before.
6. Met: Ctrl-C behaviour and `tcw serve`'s SIGTERM test unchanged.
7. Met: `docs/guide/configuration.md`, `skills/configure/references/work.md` and both entry files match the code.
8. Met: full suite above.
9. Met: a signal while the output pipes drain (the hook's shell gone, a child still holding the pipe) kills what the hook started, for SIGTERM and Ctrl-C.
10. Met: a SIGTERM while the hook starts is not lost; a SIGTERM before a failed start is handed back and the "could not be started" error goes on.

## Findings, and what was done

1. Accepted and fixed (82cd2443), from the first review: a SIGTERM arriving
   as the previous handler was being put back was absorbed, leaving
   `run_generate`'s own handler installed for good. It is now handed on to
   the previous handler, which is restored. Test added (three cases); it
   failed before.
2. Accepted and fixed (82cd2443): the kill region now starts right after
   `Popen`, so a Ctrl-C while the buffers are made cannot lose the hook (a
   leftover of TCW-139).
3. Accepted and fixed (32ce15c3), from the adversarial review: a Ctrl-C
   during the handler swap could leave the handler installed; the error is
   now built first and the catch marks itself installed before the swap.
4. Not taken up: a SIGTERM arriving while a Ctrl-C is already being handled
   is recorded but not handed on, so `tcw` ends by SIGINT rather than
   SIGTERM; it still ends, the hook is killed and the handler restored.
5. Not taken up (known since TCW-139): a Ctrl-C raised inside `Popen` after
   the fork.
