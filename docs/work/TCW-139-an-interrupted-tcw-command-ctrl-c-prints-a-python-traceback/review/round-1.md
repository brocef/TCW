---
verdict: accepted
judges: 1
---

# Review — round 1

Reviewed by a read-only reviewer agent that did not write the code, against
the spec (revised at implement after the advisors), plan,
`capabilities.yaml` and commit ab038c01. Its one blocking finding was fixed
in 5e373533 before this verdict.

## Checks run for this verdict

- Bare `pytest` from the repository root, as CI runs it, on the merge of
  all four items (f261ff9e): `8518 passed, 115 skipped in 1122.55s (0:18:42)`.
  The review fixes after it changed only `tests/test_interrupt.py`,
  `tests/serve/test_process.py` and `tests/test_possessive_wording.py`;
  those three files rerun on 7495db16: `23 passed`.
- `tcw validate` on 7495db16: 0 errors, 0 warnings, 0 unresolved.
- `documentation-sync`: run once over the combined change of TCW-132, 139,
  142 and 144 after the review fixes. Fired and answered: each item's
  upcoming changelog and release-notes files, the guides (`cli.md`,
  `web-viewer.md`, `multi-repo.md`, `taxonomy-and-capabilities.md`,
  `linking-and-validation.md`), the work skill's exit-code table and
  `docs/use-cases.md` S-8 (TCW-139). The TCW-132 and TCW-139 changelog
  entries were updated to name their review fixes. README, the Jira guide
  and the configuration references do not fire.

## Acceptance criteria

1. Met: an interrupt during `tcw work advance` with a `pre` hook running ends by SIGINT (return code -2), empty stdout, last stderr line `tcw work advance: interrupted`, no traceback, item still at its stage.
2. Met: Ctrl-C on `tcw serve` ends by SIGINT with exactly `tcw serve: interrupted`; in process, the port is closed.
3. Met: SIGTERM on `tcw serve` still `stopped`, exit 0; that test unchanged.
4. Met: an interrupted `generate` hook's process is gone within 10 seconds.
5. Met: `main` returns 130 in process with the one line; `run()` ends by SIGINT only after an interrupt, and exits normally otherwise.
6. Met: `INTERRUPTED = 130`; a 130 row in `tcw --help`, `docs/guide/cli.md`, the capability description and `skills/work/references/commands.md`, all checked by tests.
7. Met: `docs/guide/web-viewer.md` says what Ctrl-C and SIGTERM each do to `tcw serve`.
8. Met: full suite above.

The signal tests passed five times in a row, and three more times with 36
busy processes on an 18-core machine (reviewer's runs).

## Records

`cli/rely-on-one-output-contract` gains the interrupt sentence and the 130
row, both matching the code.

## Findings, and what was done

1. Accepted and fixed (5e373533): the three tests that send a real SIGINT
   hung 60 seconds and failed when pytest ran with SIGINT ignored, as a job
   started with `&` by a non-interactive shell does; the child inherited
   the ignored signal. The tests now reset SIGINT to its default in the
   child. Rerun under `bash -c '... & wait'`: 20 passed.
2. Checked, no change: `run()` after `os.kill`. With SIGINT ignored by
   the parent it still dies by SIGINT (the default handler is put back
   first); with it blocked, it exits normally with 130. No hang.
3. Checked, no change: on both signals `tcw serve` closes its socket and
   removes the unpacked client; nothing catches `_Terminated` by mistake.
   A SIGTERM in the instant before the handler's `try` still prints a
   traceback, as before this change.
4. Not taken up: on Windows, `os.kill(pid, SIGINT)` would end the process
   with exit 2. Windows is a non-goal of the spec.
5. Not taken up: a few milliseconds between starting a `generate` hook and
   guarding its wait, in which an interrupt leaves the hook running.
   Negligible.
6. Noted: an editable install made before this change keeps calling `main`
   until reinstalled (the changelog says so). The shared install on this
   machine was reinstalled for this review.
