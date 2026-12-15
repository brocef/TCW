---
verdict: accepted
judges: 1
---

# Review round 1

Reviewed by a separate read-only agent (`tcw:reviewer`), not the agent that wrote the code, over branch `fix/TCW-147` against main. Recorded by the coordinating session of the autonomous bug run on 2026-12-15.

## Checks run for this round

- **Suite, as CI runs it:** the reviewer's run ended `2 failed, 9296 passed, 115 skipped in 2833.72s`, on a heavily loaded machine; the one failure it could name, `tests/test_check_versions.py::test_a_hanging_cli_is_abandoned_silently[hangs and ignores TERM]` (a file this change does not touch), passed alone (36 passed). The reviewer made acceptance conditional on a clean rerun. The coordinating session reran the whole suite from the worktree root with `-rf`: **`9298 passed, 115 skipped in 1345.65s`**, no failures.
- **Documentation entries** (`tcw work docs`, read entry by entry; the `documentation-sync` skill itself was not invoked by a subagent): fired and answered: both guides (`docs/guide/linking-and-validation.md`, `docs/guide/taxonomy-and-capabilities.md`), `docs/guide/jira.md`, `skills/capabilities/SKILL.md`, and the upcoming changelog and release-note entries. `docs/development/use-cases.md` correctly unchanged.

## Acceptance criteria

Each scenario was run by the reviewer with the branch's `tcw` in scratch projects.

1. **Met.** Two entries into a missing project print `unresolved`, the no-ledger entry `error`; `1 error, 0 warnings, 3 unresolved`, exit 1; without the no-ledger entry, exit 0.
2. **Met.** A ledger in an unfetched repository: `unresolved` with the store's "has not been provisioned here", from another project and from its own (on main it wrongly said "keeps no capabilities ledger").
3. **Met.** A parent whose configuration is not valid YAML: `error`, exit 1; with the parent's folder removed: `unresolved`, exit 0.
4. **Met.** The kept error keeps today's message.
5. **Met.** A ledger file that is not valid YAML: `error`.
6. **Met for criterion 1** under `--remote` (`test_an_entry_into_a_missing_project_is_unresolved_with_remote`); criterion 4 under `--remote` has no test but goes through the same shared function. Live Jira not run.
7. **Met.** The one-item check gives the same severities as the full run.
8. **Met.** The records gate still refuses: "records gate: ghost.capabilities/a/b: could not be checked".
9. **Met.** Both guides list which cases are errors and which unresolved.

The full run, the one-item check and `--remote` all call `problem_level` (`tcw/validate.py:835`, `:927`, `tcw/work/jira/remote.py:577`); only an `InheritedUnavailable` whose reason is `"missing"` counts as absent.

## Capability records

`cli/validate-a-project` and `work/declare-capability-changes-in-a-child-projects-ledger` match the code.

## Findings

- **Filed as TCW-208:** a parent present here but keeping its ledger in an unfetched repository arrives as reason `"store"` and stays an error, though by UC-6 it is absent; and a project's own store declared in an unfetched repository still gives a configuration-level `error`, so a fresh clone still exits 1 in that case (as on main). Both are outside this item's spec, which the code follows faithfully.
- Noted: with a broken parent configuration, the configuration line prints as `unresolved` while the entry prints as `error` (existing behaviour plus this spec's decision).

## Autonomous decisions

- Accepted after the coordinating session's clean rerun, as the reviewer conditioned. Verdict recorded in the requester's absence (autonomous run authorised by Brian on 2026-12-15).
