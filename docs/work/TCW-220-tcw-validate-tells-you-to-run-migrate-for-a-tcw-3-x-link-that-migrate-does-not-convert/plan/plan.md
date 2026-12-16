# Plan — tcw validate tells you to run migrate for a TCW:// 3.x link that migrate does not convert

Spec: [`../spec/spec.md`](../spec/spec.md). Worked on branch `fix/TCW-206`
together with TCW-206 and TCW-219. Changes in `tcw/migrate/` are confined to
`tcw/migrate/legacy.py`'s link reader, so that a merge with TCW-235 to
TCW-238 (another agent, also in `tcw/migrate`) can be anticipated.

## Steps

**Step 1. Tests (red).**

- `tests/migrate/test_migrate_legacy.py`: AC 1 (`links_3x` finds
  `[x](TCW://C/cli/x)` and `[y](Tcw://core/T/term)`, keeps each `uri` as
  written and the span pointing at it, parses each) and AC 2
  (`parse_tcw_uri_3x("TCW://C/cli/x") is None`).
- `tests/migrate/test_migrate_references.py`: AC 3, 4 and 5 in one project:
  a description holding `[x](TCW://C/cli/old)`, `[d](TCW://app.capabilities/cli/old)`,
  and the same 3.x link in inline code and in a fenced block. After
  `tcw migrate` (exit 0): the first is `[x](tcw://app.capabilities/cli/old)`,
  the others are as written, standard error lists `write <file>: C16` and has
  no `A12` line; then `tcw validate` prints no finding naming that file.

Done when AC 1 and AC 3 fail as the spec predicts and AC 2, 4 and 5 pass.

**Step 2. The fix (green).** In `tcw/migrate/legacy.py`:

- `_LINK_RE_3X` keeps 3.x's pattern and gains `re.IGNORECASE`, which
  affects only the scheme (the rest of the pattern has no letters); its
  comment says it departs from 3.x there, and why (TCW-155, TCW-220).
- `links_3x` parses each link with its scheme put in lower case
  (`_SCHEME_3X + uri[len(_SCHEME_3X):]`), keeping `Link3.uri` as written;
  its docstring says so. `parse_tcw_uri_3x` is unchanged.

Done when every Step 1 test passes and `tests/migrate/` passes.

**Step 3. Full suite.** Bare `pytest`. Done when it passes.

## Documentation Sync

- `docs/guide/<topic>.md` [Guide-Topic-Change] fires:
  `docs/guide/linking-and-validation.md`'s "Links written for TCW 3.x"
  (`:123-134`) says migrate rewrites such a link whatever the case of its
  scheme. The migration guide (`docs/upgrading/migration-guide-3.X-to-4.0.0.md`)
  is checked for a statement about links that this contradicts, and brought
  into line if one is found.
- `docs/changelogs/upcoming/TCW-220-tcw-validate-tells-you-to-run-migrate-for-a-tcw-3-x-link-that-migrate-does-not-convert.md`
  [Any-Code-Change]: a `## Fixed` entry.
- `docs/release-notes/upcoming/<same folder name>.md` [Public-API]: a
  `## Fixes` entry.
- The rest (`README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`,
  `docs/guide/jira.md`, `examples/*/README.md`, `skills/*/SKILL.md` including
  `skills/setup` which only names `tcw migrate`, `skills/configure/references/*`,
  `docs/development/use-cases.md`): do not fire.

## Verification

- By hand: rerun the spec's reproduction script; the upper-case link is
  rewritten and migrate's report has no A12 line.
