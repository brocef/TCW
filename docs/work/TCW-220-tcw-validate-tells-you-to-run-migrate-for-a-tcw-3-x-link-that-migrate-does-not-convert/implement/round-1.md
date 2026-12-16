# Implement round 1

Worked on branch `fix/TCW-206` in the worktree `TCW-wt-bugs`, with TCW-206
and TCW-219, using the worktree's own virtual environment and its `tcw`.

## What was done, step by step

**Step 1 — tests written first (AC 1-5).**

- `tests/migrate/test_migrate_legacy.py`:
  `test_a_link_is_found_whatever_the_case_of_its_scheme` (AC 1) failed before
  the fix with `assert [] == ['TCW://C/cli/x', 'Tcw://core/T/term']`: no link
  found. `test_the_3x_parser_itself_still_reads_only_the_lower_case_scheme`
  (AC 2) passes before and after, by design: it pins that the 3.x parser is
  left as the copy of 3.x's.
- `tests/migrate/test_migrate_references.py`:
  `test_a_link_with_an_upper_case_scheme_is_rewritten_in_lower_case` (AC 3,
  4, 5) failed before the fix on the file's text: `[x](TCW://C/cli/old)` was
  left as written. The same test checks that the 4.0 address in upper case
  and the two copies in code are left, that `write <file>: C16` is listed,
  that migrate's standard error has no `A12`, and that `tcw validate`
  afterwards prints nothing naming the file and no "TCW 3.x reference".

**Step 2 — the fix.** In `tcw/migrate/legacy.py`: `_LINK_RE_3X` gains
`re.IGNORECASE` (the pattern's only letters are the scheme's), with a comment
saying it departs from 3.x there and why; `links_3x` parses each link with
its scheme put in lower case, keeps `Link3.uri` as written, and its docstring
says so. `parse_tcw_uri_3x` is unchanged. `tests/migrate/`: 474 passed
(run before the full suite). Commit `b8220a237`.

**Step 3 — documentation entries.**

- `docs/guide/<topic>.md`: fires. `docs/guide/linking-and-validation.md`'s
  "Links written for TCW 3.x" says migrate rewrites a link to
  `TCW://C/billing/pay` too, in lower case; the migration guide
  (`docs/upgrading/migration-guide-3.X-to-4.0.0.md`, "Names and addresses")
  gains the same sentence under its table.
- `docs/changelogs/upcoming/<folder>.md` and
  `docs/release-notes/upcoming/<folder>.md`: fire; written.
- The rest do not fire (no command, key, setup, skill or example changes).

## Test results

Run just now, from the worktree with its virtual environment active:

- `pytest` (bare, as CI runs it): 10002 passed, 139 skipped, exit 0, in 23
  minutes 35 seconds. It started at commit `8867e069c`; the one later code
  commit (`95d437970`) only dropped an unused key from one test's fixture,
  and that file was run again after it: 3 passed.
- `pnpm test`: 19 files, 327 tests passed. `pnpm typecheck` exit 0,
  `pnpm lint` exit 0, `pnpm check:build` exit 0 after the rebuild.

## What the plan or spec got wrong

- The plan did not foresee that the repository's link checker
  (`tests/test_documentation_layout.py`,
  `tests/test_migration_guide_4_0.py`) reads `[x](…)` link syntax inside
  backticks too: my first wording of the docs and the entry files wrote the
  example as `` `[x](TCW://C/…)` `` and failed it as a broken link. Reworded
  to "a link to `TCW://C/…`" (commit `b72d978f7`).
- The spec's sweep found one related gap that is not a case mismatch and so
  is not this item: a field value such as `tcw://C/x`, in any case, is
  reported by `parse_stored` with the advice to run `tcw migrate`, and
  migrate's field reader leaves it. Noted for the reviewer, not fixed.

## Records changed

None, as `capabilities.yaml` declares.

## Files changed under tcw/migrate

Only `tcw/migrate/legacy.py` (`_LINK_RE_3X` and `links_3x`), for anyone
merging with TCW-235 to TCW-238, which change other parts of `tcw/migrate`.

## Rejections answered

None; this is the first round.
