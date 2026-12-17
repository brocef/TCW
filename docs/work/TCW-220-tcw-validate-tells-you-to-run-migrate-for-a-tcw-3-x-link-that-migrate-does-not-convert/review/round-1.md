---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed.** A separate read-only `adversarial-code-reviewer` agent
reviewed the combined change of TCW-206, TCW-219 and TCW-220
(`4d0d4ca54..2fd9f4c97`). Its verdict: DONE; for this item, no defect. The
session that wrote the code checked each criterion again below.

## Checks run

Run just now, from the worktree with its virtual environment active, at
commit `256c2c605` (the whole change, the review fixes included):

- `pytest` (bare, as CI runs it): 10003 passed, 139 skipped, exit 0, in 20
  minutes 6 seconds.
- `pnpm test`: 19 files, 328 tests passed; `pnpm typecheck` exit 0;
  `pnpm lint` exit 0; `pnpm check:build` exit 0.

`documentation-sync` was invoked over the whole change: `docs/guide/<topic>.md`
(the linking guide, and the migration guide under `docs/upgrading/`),
`docs/changelogs/upcoming/<folder>.md` and
`docs/release-notes/upcoming/<folder>.md` fire and are written; the others
do not fire.

## Acceptance criteria

1. **Met.** `test_a_link_is_found_whatever_the_case_of_its_scheme`; red
   before the fix (no link found).
2. **Met.** `test_the_3x_parser_itself_still_reads_only_the_lower_case_scheme`.
3. **Met.** `test_a_link_with_an_upper_case_scheme_is_rewritten_in_lower_case`:
   the link is rewritten to `tcw://app.capabilities/cli/old`, the file is
   listed with C16, no A12 line, and `tcw validate` afterwards names neither
   the file nor a 3.x reference. Red before the fix.
4. **Met.** Same test: `TCW://app.capabilities/cli/old` is left as written.
5. **Met.** Same test: the inline-code and fenced copies are left.
6. **Met.** The suite line above.

## Reviewer findings and their disposition

- `re.IGNORECASE` reaches only the scheme: the reviewer checked that nothing
  after `tcw://` in the pattern names a letter, including characters above
  U+007F that fold to t, c or w. Agreed (`tcw/migrate/legacy.py`,
  `_LINK_RE_3X`).
- The edit span and new text are right for a mixed-case link, since
  `references.py`'s `links` cuts the scheme by length and replaces exactly
  the span `Link3` records. Agreed.
- No other consumer of `links_3x` or `Link3.uri`. Agreed (`grep -rn
  "links_3x" tcw` finds only `tcw/migrate/references.py`).

Not this item, recorded in the spec's sweep and the implement round: a field
value such as `tcw://C/x`, in any case, gets advice to run `tcw migrate`,
which leaves it.

## Files under tcw/migrate

Only `tcw/migrate/legacy.py`, for the merge with TCW-235 to TCW-238.

## Records

`capabilities.yaml` declares no change; the migrate and reference records
still describe the code.

## Verdict

Accepted. The qa verdict belongs to the session that started this work.
