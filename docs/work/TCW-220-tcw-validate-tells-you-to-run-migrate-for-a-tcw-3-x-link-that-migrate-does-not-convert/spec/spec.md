# Spec — tcw validate tells you to run migrate for a TCW:// 3.x link that migrate does not convert

## Capability changes

None. [Reference a TCW object](tcw://tcw.capabilities/cli/reference-a-tcw-object)
says a link in a TCW 3.x form "is reported as needing tcw migrate", and
[Migrate a TCW 3.x project to TCW 4](tcw://tcw.capabilities/cli/migrate-a-tcw-3-x-project-to-tcw-4)
says migrate rewrites a 3.x project's references. Neither says the scheme
must be lower case; this fix makes migrate do what both already promise for a
link whose scheme is written in another case.

## Problem

**Reproduced** on 2026-12-16 against `main` at `4d0d4ca54`: a 3.x project
(`tcw-config.yaml` at its root) whose capability description holds
`See [x](TCW://C/cli/old) and [y](tcw://C/cli/old).` After `tcw migrate`
(exit 0) the file reads
`See [x](TCW://C/cli/old) and [y](tcw://app.capabilities/cli/old).`: the
lower-case link is rewritten and the upper-case one is left. Migrate's own
check after the run then lists, under "needs attention",
`A12 docs/capabilities/cli/old/description.md: TCW://C/cli/old is a TCW 3.x reference; TCW 4 writes tcw://<project>.<namespace>/<id-path> (run 'tcw migrate' in this project)`,
and `tcw validate` reports the same line as an error, exit 1. Running
`tcw migrate` again, as the advice says, changes nothing for that link. So
the advice is false, and migrate gives it about itself.

**Why.** Since TCW-155 the 4.0 code reads the `tcw://` scheme in any case
(`has_scheme`, `tcw/ids.py:245-251`), and `tcw validate`'s Markdown link
pattern ignores case (`_LINK_RE`, `tcw/validate.py:56`). A link whose body is
in the 3.x form, `[<project>/]<axis>/<ref>` with `T`, `C` or `W`, is
recognised by `is_3x_address` (`tcw/ids.py:254-263`), which puts the scheme in
lower case before matching, and `resolve_address` refuses it with
`three_x_address_message`, which names `tcw migrate` (`tcw/refs.py:61-62`,
`tcw/ids.py:266-268`).

Migrate finds the 3.x links in a Markdown file with `links_3x`
(`tcw/migrate/legacy.py:587-604`), which uses `_LINK_RE_3X`
(`tcw/migrate/legacy.py:520`), a copy of 3.x's link pattern that matches only
the lower-case scheme, and parses each with `parse_tcw_uri_3x`
(`tcw/migrate/legacy.py:545-560`), which also requires the lower-case scheme
(`:548`). `MigrationReferences.links` (`tcw/migrate/references.py:165-200`)
rewrites only what `links_3x` returns. A `TCW://` link is never seen.

**Which fix.** The request offers two: let migrate read the scheme in any
case, or make validate tell the user to fix such a link by hand. The first
makes the advice true, keeps one message for every 3.x link, and matches what
TCW-155 did for a move (TCW writes the scheme as `tcw://`). The second keeps
migrate a strict copy of what 3.x read, which matters only for a reader
checking that migrate changes no more than 3.x would have treated as a link;
but the author of `[x](TCW://C/cli/old)` meant a TCW link, and a 4.0 project
treats it as one. This spec takes the first.

**The sweep.** Every place 4.0 advises `tcw migrate` for something in a 3.x
form, checked for the same mismatch (the advice reads more than migrate
converts):

- `three_x_address_message` (`tcw/ids.py:266`), reached only from
  `resolve_address` (`tcw/refs.py:61-62`) and `parse_address`
  (`tcw/ids.py:275-276`) for an address with a scheme: the case found here.
  `tcw validate` reaches it through Markdown links (`_LINK_RE`), and any
  other caller that parses an address with a scheme; migrate reads YAML
  fields through
  `owner_of` (`tcw/migrate/references.py:107`), which converts bare 3.x
  values (`cli/x`), never a value carrying a scheme, in either case. Not a
  case mismatch, so not this item.
- `three_x_stored_message` (`tcw/ids.py:341-343`, raised by `parse_stored`,
  `:346-356`): a field value with no `.` before its first `/`. A value such
  as `tcw://C/x` stored in a field also lands here, in either case, and
  migrate's field reader leaves it in either case too. Assumption, not
  checked against 3.x's writer: 3.x stored bare values in fields, which is
  all migrate's field reader handles, so such a value is a hand edit. Either
  way the scheme's case makes no difference to it, so it is not this defect;
  noted for the reviewer.
- The axis letter: `is_3x_address` requires it in upper case
  (`tcw/ids.py:261-263`), while `parse_tcw_uri_3x` accepts either
  (`tcw/migrate/legacy.py:555`), so migrate converts at least as much as
  validate advises it for. That direction makes no false advice; left as is.
- `grep -rn 'tcw://' tcw/migrate` finds no other scheme comparison.

## Goals

- `tcw migrate` rewrites a 3.x Markdown link whatever the case of its
  `tcw://` scheme, writing the new address with `tcw://` in lower case, like
  any other link it rewrites.
- After that, `tcw validate` has nothing to say about the link, so its advice
  to run `tcw migrate` is true for every link it gives it for.

## Non-goals

- Changing what `tcw validate` prints for a 3.x link, or which links it
  calls 3.x.
- A lower-case axis letter (`tcw://c/cli/x`): see the sweep.
- Any other part of migrate. Another agent is changing migrate's advice for
  putting a file back (TCW-235 to TCW-238); this change touches only the 3.x
  link reader in `tcw/migrate/legacy.py` and adds tests.
- TCW-206, which reorders `tcw validate`'s closing lines.

## Design

**D1. The 3.x link reader reads the scheme in any case.** `links_3x`
(`tcw/migrate/legacy.py:587`) finds links with the 3.x pattern made to ignore
the case of the scheme, and parses each with the scheme put in lower case,
so `parse_tcw_uri_3x` itself stays the faithful copy of 3.x's parser its
docstring says it is. `Link3.uri` keeps the text as written, so the edit
replaces exactly what is in the file and the report names it as written.
The comments say what departs from 3.x and why (TCW-155, TCW-220).

**D2. The rewritten link is in lower case.** `MigrationReferences.links`
already writes the new address through `FullId.address()` or `tcw://` +
the full identifier (`tcw/migrate/references.py:182,195`), and strips the
scheme by its length, not its spelling (`:171`), so no change is needed
there; a test pins it.

**D3. A link already in 4.0 form is left**, in any case: `links` skips a body
that `looks_full` (`tcw/migrate/references.py:172`), so `TCW://app.capabilities/cli/old`
is not touched. A test pins it.

## Abstraction litmus test

No new operation, and no operation changed. Migrate's reading of 3.x files is
a one-off conversion of repository files, which the repository owns; no
backend operation is involved.

## Use cases

- **UC-1 A single project**: the case reproduced above; migrate converts the
  link and validate is clean after it.
- **UC-2, UC-3, UC-4, UC-7, UC-8**: a link to another project's object
  (`TCW://core/T/invoice`) goes through the same owner lookup as a lower-case
  one (`link_owner_3x`); nothing new is read across projects.
- **UC-5 / S-3**: links in files are the same in both backends.
- **UC-6**: unchanged; a link whose owner is not on this machine is handled
  as a lower-case one is.
- **S-9 Upgrades**: this is an upgrade path. Migrate on an already-4.0
  project rewrites 3.x links too (checked: a `tcw://C/cli/old` link written
  into a migrated project is rewritten by a second `tcw migrate`), so the
  advice works there as well.
- **S-1, S-2, S-4, S-5, S-6, S-7, S-8, S-10, S-11, S-12**: not touched.

Checklist: 1 unchanged; 2 writes only the file holding the link, in the
project being migrated, as today; 3 as today; 4 no backend; 5 no person
assumed; 6 no harness feature; 7 migrate's stop and resume are unchanged;
8 no cost; 9 no format or key change; 10 tested through `tcw migrate` on a
3.x project.

## Acceptance criteria

1. `legacy.links_3x("[x](TCW://C/cli/x) [y](Tcw://core/T/term)")` returns two
   links whose `uri` is the text as written and whose `parsed` is
   `TcwRef3("", "C", "cli/x")` and `TcwRef3("core", "T", "term")`.
2. `legacy.parse_tcw_uri_3x("TCW://C/cli/x")` still returns `None` (the 3.x
   parser itself is unchanged).
3. `tcw migrate` on a 3.x project whose description holds
   `[x](TCW://C/cli/old)` rewrites it to `[x](tcw://app.capabilities/cli/old)`,
   lists the file as written, and reports no A12 line for it; `tcw validate`
   afterwards reports no finding for that file.
4. A link already in 4.0 form with an upper-case scheme,
   `[d](TCW://app.capabilities/cli/old)`, is left as written by migrate.
5. A `TCW://` link inside inline code or a fenced block is left as written.
6. The suite passes as CI runs it (bare `pytest`).

### Coverage

| #   | D1               | D2               | D3                 |
| --- | ---------------- | ---------------- | ------------------ |
| 1   | legacy unit test | n/a: no rewrite  | n/a: no rewrite    |
| 2   | legacy unit test | n/a              | n/a                |
| 3   | migrate test     | migrate test     | n/a: 3.x body      |
| 4   | migrate test     | n/a: not rewritten | migrate test     |
| 5   | migrate test     | n/a: not rewritten | n/a              |

## Risks

- **Migrate now rewrites text 3.x did not treat as a link.** Only a Markdown
  link whose target is `tcw://` in another case and whose body parses as a
  3.x reference; 4.0 already treats that text as a TCW link and calls it an
  error, so leaving it was never the outcome anyone wanted.
- **A merge with TCW-235 to TCW-238**, which change other parts of
  `tcw/migrate`; this change is confined to `links_3x` and the pattern above
  it.
