# Implement — round 1

The lifecycle was worked by hand: `tcw/` was being edited, so the `tcw` CLI
did not drive it (CLAUDE.md's exception). This round was done in an
autonomous run with no person present; the decisions taken in the user's
place are listed at the end.

## What was done, by plan step

1. Four tests appended to `tests/test_cli_contract.py`, in a section headed
   `TCW-142`, written before the fix. Each also asserts that the root's
   report (`tcw: error` or the root's usage) is absent, so it cannot pass by
   matching the old message. Run on the unchanged code: 50 failed, 1 passed.
   Every failure showed the root's usage and the line
   `tcw: error: unrecognized arguments: …`, which is the defect and not some
   other cause: test 1 (`project info core`), test 3
   (`work list extra1 extra2`), and test 2 for all 48 leaf commands. Test 4
   (an unknown option before the command) passed, as planned: it guards
   against the fix reaching the root.
2. `SuggestingParser.parse_known_args` in `tcw/cli_suggest.py`: after
   argparse parses, a parser that `attach_index` walked and that is not the
   root calls its own `error` with any leftover arguments, using argparse's
   own message, `_('unrecognized arguments: %s') % ' '.join(extras)`, with
   `_` imported from `gettext` as argparse does. The class docstring gains
   one sentence saying so. `tcw/cli.py` is unchanged.
3. Documentation: `docs/changelogs/upcoming/<folder>.md` (`## Fixed`,
   `## Internal`), `docs/release-notes/upcoming/<folder>.md` (`## Fixes`),
   and the usage-error sentence in `docs/guide/cli.md`, which now names "an
   argument the command does not take". The other entries from
   `tcw work docs` do not fire, as the plan said: no skill, guide or README
   quotes `unrecognized` or `tcw: error`.

## Test results (run in this session, Python 3.14.6)

- The four new tests after the fix: 51 passed (1 + 48 + 1 + 1).
- `tests/test_cli_contract.py`, `tests/test_cli_help_standard.py`,
  `tests/test_command_suggestions.py`, `tests/test_cli_guide.py`,
  `tests/test_documented_cli_surface.py`, `tests/test_stdin_cli.py`,
  `tests/test_cli_handler.py`, `tests/test_taxonomy_labels.py`:
  755 passed, 18 skipped in 44.29s. No existing test changed.
- `tcw validate` from the worktree root: 0 errors, 0 warnings, 0 unresolved.
- The whole suite was not run here; the main session runs it on the merged
  result.
- By hand, with `.venv/bin/tcw` from this checkout, each exited 2 with 0
  bytes on standard output:
  - `tcw project info core` printed `usage: tcw project info [-h] [--json]`
    and `tcw project info: error: unrecognized arguments: core`, exactly
    AC 1.
  - `tcw work list extra1 extra2` printed the `tcw work list` usage, then
    `tcw work list: error: unrecognized arguments: extra1 extra2`.
  - `tcw taxonomy list zzz` ended with
    `tcw taxonomy list: error: unrecognized arguments: zzz`.
  - `tcw work show x --zz` ended with
    `tcw work show: error: unrecognized arguments: --zz`.
  - `tcw --zz work list` is unchanged: the root's usage and
    `tcw: error: unrecognized arguments: --zz`.
- A `SuggestingParser` made on its own (never walked by `attach_index`)
  still returns its leftovers: `parse_known_args(['a', 'b'])` gave
  `(Namespace(), ['a', 'b'])`.
- **Python 3.11 (AC 6): source-verified, not run.** No 3.11 interpreter is
  on this machine. The fix needs argparse's `_SubParsersAction.__call__` to
  call the command parser's public `parse_known_args`. Read from source here:
  3.12.13 calls `parser.parse_known_args(arg_strings, None)` and 3.14.6 calls
  `subparser.parse_known_args(arg_strings, None)`; the advisors confirmed
  that 3.11 makes the same public call. CI's 3.11 job is the run that proves
  it.

## What the plan or spec got wrong

- The plan's code sketch returned early for the root and then guarded with
  `root is not None`; the advisors asked for one condition,
  `root is not None and root is not self`, and for argparse's translated
  message rather than a plain string. Both were applied; the behaviour is
  the one the plan described.
- Neither document named a side effect: a top-level option given after a
  command, such as `tcw work list -C /tmp`, is now reported with
  `tcw work list`'s usage, which does not list `-C`. It was refused before
  too (checked with the unchanged installed `tcw`: the root's usage,
  `tcw: error: unrecognized arguments: -C /tmp`, exit 2), so nothing that
  worked stops working, but the usage shown no longer hints where `-C`
  goes. The release note now says that `tcw`'s own options go straight
  after `tcw`.
- The branch this round started on predated the commits that wrote the spec
  and plan; it was fast-forwarded to `main` first.

## Records changed

None. No capability, taxonomy term or configuration key changes (spec,
Capability changes).

## Rejections answered

None (first round).

## Autonomous decisions

- Does Python 3.11 reach the override? Codex: yes, 3.11's subcommand action calls the public `parse_known_args`, as 3.12 and 3.14 do. Second advisor: the same. Chosen: keep the fix in the parser class and record 3.11 as source-verified, not run, with CI's 3.11 job as the proof, because no 3.11 interpreter is available here.
- How is the override guarded? Codex: only parsers inside the tree, never the root. Second advisor: the same, written as `root is not None and root is not self`. Chosen: that condition, so the root and any parser outside the tree both keep argparse's behaviour.
- Which message text? Codex: argparse's own. Second advisor: the same, through gettext's `_` as argparse uses it. Chosen: `_('unrecognized arguments: %s') % ' '.join(extras)`, so the words stay argparse's (a spec non-goal) and follow any translation argparse uses.
- A top-level option after a command is now reported against the command's usage. Codex: accept it. Second advisor: accept it, and mention it in the release note if a user could notice. Chosen: accepted and mentioned, because a user could notice that the usage shown no longer lists `-C`.
- (My own) Each new test also asserts that the root's report is absent, following `docs/lifecycle/implementation.md`'s rule on replaced messages; the exact last-line assertions would already fail on the old text, so this adds a second check rather than changing what is tested.
- (My own) The in-process tests share one helper, `_usage_error`, which asserts exit code 2 and empty standard output, so "exit 2, nothing on standard output" is checked the same way for every criterion (`implementation.md`'s one-property-one-helper rule).
- (My own) The branch was fast-forwarded to `main` before starting, because the spec and plan existed only there.
