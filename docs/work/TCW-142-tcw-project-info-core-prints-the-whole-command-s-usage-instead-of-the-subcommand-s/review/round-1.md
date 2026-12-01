---
verdict: accepted
judges: 1
---

# Review — round 1

Reviewed by a read-only reviewer agent that did not write the code, against
the spec, plan and commit eaf068e9. No capability change is declared, and
`cli/rely-on-one-output-contract` already promised this behavior.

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

1. Met: `tcw project info core` (through the reinstalled `run()` entry point and `python -m tcw.cli`) prints exactly `usage: tcw project info [-h] [--json]` and `tcw project info: error: unrecognized arguments: core`, nothing on stdout, exit 2.
2. Met: every one of the 48 commands reports an unknown option with its own usage (`test_every_command_reports_an_unknown_option_with_its_own_usage`).
3. Met: `tcw work list extra1 extra2` names both (`test_several_extra_arguments_are_reported_together`).
4. Met: an unknown option before the command keeps the root's usage (`test_an_unknown_option_before_the_command_is_still_the_roots`).
5. Met: no existing test changed; full suite above.
6. Met on Python 3.11 by running it, not only by reading: the reviewer found a CPython 3.11.4 on this machine and ran criteria 1-4 with it (50 of 51 new tests passed; the one that failed could not import PyYAML in the reviewer's makeshift setup, and the same case passed by hand). argparse calls the subparser's public `parse_known_args` on 3.11 (line 1241), 3.12 and 3.14.

## Interaction with the other items

TCW-139 wraps parsing in `main` in a `KeyboardInterrupt` handler; the
`SystemExit(2)` from `parser.error` passes through `main` and `run()`
unchanged. Both items edited `docs/guide/cli.md`, in separate places; the
merged file reads correctly.

## Findings, and what was done

1. Accepted as is: `tcw --zz work list extra` now reports only
   `tcw work list: error: unrecognized arguments: extra`; `--zz` is named
   once `extra` is removed. Before, the root named both. Still exit 2, and
   the user is told about each in turn; not worth extra code.
2. Accepted as is (disclosed at implement, in the release note): a
   top-level option after the command, such as `tcw work list -C dir`, was
   refused before and is now reported with `tcw work list`'s usage.
3. Not taken up: the test helper `run` in `tests/test_cli_contract.py`
   replaces `PYTHONPATH` entirely; harmless in CI.
