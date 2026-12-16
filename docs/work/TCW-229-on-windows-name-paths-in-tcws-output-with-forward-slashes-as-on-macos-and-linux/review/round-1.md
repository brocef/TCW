---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed.** A separate read-only reviewer agent (`tcw:reviewer`),
which wrote none of the code, judged commit `e70dd31a` against `1d6d9be8`.
It ran the full suite in a copy extracted with `git archive`, with
`PYTHONPATH` set so that `tcw` subprocesses also imported the copy. Measured
against `sweep230.fails`, nothing fails that passed before. Its stage text
came from `tcw work stage prompt review`.

## Criteria

- **AC1–AC6: met.**
  - The reviewer ran the hand checks for AC1, AC2 and AC6 again, in its own
    project.
  - It mutation-checked AC4 and AC5: with `__post_init__` doing nothing, or
    `_located` back to a leading `/`, the test goes red.
- **AC7: not met.** These tests fail because TCW prints `\` where they
  expect `/`:
  - `test_show_with_another_item_unreadable`: `tcw/work/record.py:22`,
    joined in `tcw/work/cli.py`;
  - `test_unreadable_records_are_named`: `tcw/rewrite.py:541`;
  - `test_ac19_an_unreadable_capabilities_yaml_stops_a_rename`: the same
    site.

  And `test_by_field_not_by_value_the_rest_are_mentions` fails the other
  way: its expected text still holds `\`.

  The round's claim that none of the 250 remaining failures is this item's
  is false.
- **AC8.** Not checkable here; CI checks it.

## Findings

1. **High (AC7).** The four tests above.
2. **Medium.** Messages still print native paths that no test checks:
   - `tcw/store/project.py:2234` (`no folder next to …`, about 40 hits in a
     full run), `:1640`, and `:2348` (whose test at
     `tests/test_manifest_cli.py:369` expects the native form);
   - `tcw/provision.py` `:144`, `:155`, `:258`, `:261` and `:313`;
   - `tcw/cli.py:324`;
   - `tcw/work/advance.py:104`;
   - `user_config_label()`, used in `tcw/work/cli.py:108` and
     `tcw/work/scoped.py:52`;
   - the removed-`extends` message.
3. **Medium.** `tcw/work/gates.py:361` strips the label from a problem that
   is now built with `path_text(name)`. A capability name written with `\`
   on Windows shows its label twice.
4. **Low.** `tcw/work/jira/client.py:194` passes the request URL's path
   through `path_text`. A URL is a value, not text for a person. It does no
   harm today only because every segment is quoted.
5. **Low.** No test pins the either-spelling handlers at
   `tcw/store/fs.py:4273` and `tcw/validate.py:328`. With both reduced to
   the native spelling, nothing goes red.
6. **Low.** `path_text` is also applied to values that are not paths:
   - an int and a noun in `tcw/migrate/report.py:182`;
   - stage names, slugs and `Slug`s in `advance.py`, `resolve.py` and the
     Jira backend;
   - an error in `tcw/validate.py:745`;
   - user-written configuration values, such as `repository.checkout`, a
     store's `path`, and the paths of the documentation entries.

   The spec lists configuration values quoted in a message as a non-goal.
7. **Nits.**
   - Unused imports in `tcw/ids.py`, `tcw/serve/work.py` and
     `tcw/work/jira/remote.py`.
   - The release note uses the heading `## Changes`; the README's headings
     are `## Fixes` and `## Improvements`.
   - `tests/test_store_provisioning.py:893` wraps command words in `Path`.

All of them go to implement round 2.
