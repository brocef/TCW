# Plan — Read an upper-case TCW:// Markdown link in validate, a move's rewrite and the web app

Follows [the spec](../spec/spec.md); "AC n" is its acceptance criterion n. The
spec takes outcome 1 (the scheme is read in any case everywhere and written in
lower case), marked [SIGNIFICANT], after consulting two advisors (the spec's
"Autonomous decisions").

This item changes TCW's own code, so from step 1 on the lifecycle is worked by
hand (this repository's `CLAUDE.md`): move the ticket to `implement` before
step 1, and do yourself what the move's checks would have done.

Each step writes its tests first and sees them fail for the reason given.
Run the Python suite as CI does, with bare `pytest`; the web tests with
`pnpm test`.

## Step 1 — the shared parser accepts the scheme in any case

Tests first. Commit `c05b6ba8`'s test and the three that pin the same
refusal elsewhere are replaced, not deleted, so that each place keeps a test:

- `tests/test_ids.py:228-237`,
  `test_an_upper_case_scheme_is_refused_as_an_address_not_a_folder`: rename
  to `test_an_upper_case_scheme_is_read_as_the_address`, same three
  parameters. Assert `sort_input(text, "work", KEY)` gives the same result
  as for `"tcw://" + text[6:]` for the two object addresses, and, for
  `TCW://demo.path/`, the same "names a folder, not a …" refusal as the
  lower-case form gives. Add `test_parse_address_reads_the_scheme_in_any_case`:
  `parse_address("TCW://demo.work/x") == parse_address("tcw://demo.work/x")`
  and its `.address()` starts with `tcw://` (Design 3's lower-case
  output). Add `test_upper_case_after_the_scheme_is_still_refused` (AC 5):
  `TCW://Demo.work/x` raises `MalformedId` containing
  `the part before the first '/' is lowercase`. Add
  `test_a_3x_address_with_an_upper_case_scheme_is_still_3x` (AC 6):
  `is_3x_address("TCW://T/x")` is true, and `parse_address` raises
  `ThreeXReference`. All but the last fail on `main`.
- `tests/test_run_in_folder.py:71-75`,
  `test_an_uppercase_scheme_is_a_refused_address_not_a_folder`: rename to
  `test_an_uppercase_scheme_is_read_as_an_address`; `tcw -C TCW://demo.path/
  work list` exits 0, as with `tcw://demo.path/` (AC 4).
- `tests/test_store_addresses.py:369-382`: rename to
  `test_a_location_with_an_uppercase_scheme_is_read_as_the_address`; set the
  location to `TCW://app.path/other` and assert `tcw validate` reports the
  same thing for that location as for `tcw://app.path/other` (compare the
  two runs' lines for `{component}.path` with the scheme's case aside),
  and never `is not a tcw:// address` (AC 4).
- `tests/test_tree_move.py:537-551`,
  `test_into_takes_an_object_address_and_refuses_any_other`: drop
  `TCW://app.capabilities/work` from the refused list and its docstring's
  "or the scheme in upper case"; keep the folder-address refusal. Add a case
  that `--into TCW://app.capabilities/work` succeeds with the same output
  line as the lower-case run (each from a fresh fixture).
- Unchanged: `tests/work/test_init_provision.py:80-95` (`tcw project new`
  refuses an address in any case as a store path; `tcw/cli.py:64-71` stays).

Then `tcw/ids.py`:

1. `parse_address` (`:270`): `not text.startswith(SCHEME)` becomes
   `not has_scheme(text)`. Nothing after the scheme changes.
2. `is_3x_address` (`:256`): the same test, and the match at `:260`
   becomes `_THREE_X_ADDRESS.fullmatch(SCHEME + text[len(SCHEME):])` (the
   axis letter must stay upper case, so no `re.IGNORECASE`).
3. `sort_input` (`:388`): `_address_rename(text) if
   text.startswith(SCHEME) else ""` becomes `_address_rename(text)`, and the
   comment at `:383-384` says `TCW://` is read as the address.
4. `has_scheme`'s docstring (`:245-251`): the scheme is read in any case
   by `parse_address` too (RFC 3986 section 3.1), and TCW writes it in lower
   case.

Then grep for any other case-sensitive test of the scheme that reads an
address: `grep -rn 'startswith(SCHEME)\|startswith("tcw://' tcw` should show
none outside `tcw/migrate/` (out of scope, spec Non-goals). Done when
`pytest tests/test_ids.py tests/test_run_in_folder.py
tests/test_store_addresses.py tests/test_tree_move.py tests/work` passes.

## Step 2 — validate reads the link

Tests first, in `tests/test_validate.py` beside
`test_malformed_link_is_a_problem` (`:123`), using its `node` and `_body`
helpers:

- `test_an_upper_case_scheme_link_is_read`, parametrized over `TCW` and
  `Tcw` (AC 1): `FsTaxonomyStore.open(root).add("Login", slug="auth")`;
  `_body(root, "signin", f"See [x]({scheme}://test-project.taxonomy/auth).")`;
  `validate(root) == []`. Then the same with `.../nope`: one finding, at
  severity `error`, and the same finding text (scheme aside) as the
  lower-case `tcw://test-project.taxonomy/nope` gives. The second half fails
  on `main` (no finding).
- `test_an_upper_case_scheme_link_in_code_is_ignored` (AC 2): a link to
  `nope` in inline code and in a fenced block; `validate(root) == []`.
  Passes on `main` and after.
- `test_links_outside_code_give_positions_in_the_original_text`
  (`:589`): add a case with `TCW://` and assert it is yielded with its
  position and its text as written.

Then `tcw/validate.py:54`: `_LINK_RE = re.compile(r"\]\((tcw://[^)\s]+)\)",
re.IGNORECASE)`, with a comment: the scheme is read in any case, as
`parse_address` reads it (TCW-155). Update `links_outside_code`'s docstring
(`:105`) to say "in any case". Done when the new tests and `pytest
tests/test_validate.py` pass.

## Step 3 — a move rewrites it in lower case

Confirm by reading `tcw/rewrite.py:339-363` that `rewrite_links` uses
`links_outside_code` and `parse_address` and writes
`changes[found].address()` (`:348`), the canonical lower-case address; no
code change is expected. Pin it with a test in `tests/test_tree_move.py`,
beside the test at `:383` that renames a capability linked from a
description: `test_a_move_rewrites_an_upper_case_scheme_link_in_lower_case`
(AC 3). The description holds both `[a](tcw://core.capabilities/cli/x)` and
`[b](TCW://core.capabilities/cli/x)`; after the rename both read
`tcw://core.capabilities/cli/y`, and the command's output has no
`names core.capabilities/cli/x, not rewritten` line for the file. Fails on
`main` (`b` is left alone and listed). Done when `pytest
tests/test_tree_move.py tests/test_rewrite.py tests/test_record_layout_move.py`
passes.

## Step 4 — the web app, test first

In `web/client/src/ui/shared-components.test.tsx`, beside
`shows an unresolved reference inert, with the reason it failed` (`:237`),
two tests (AC 7), rendering `Markdown` with `resolveLinks` and the source
`See [the epic](TCW://p.work/x).` (follow how `renderResolved` mocks the
request; if it builds the source from a fixed URI, add a parameter for the
URI rather than copying it):

- `"resolves a link whose scheme is upper case"`: the mocked
  `/api/resolve` answers `{"TCW://p.work/x": {ok: true, axis: "work", key:
  "p.work/x"}}`. Assert the request's `uris` is `["TCW://p.work/x"]` and the
  anchor's `href` is the app route (`pathFor`), as the lower-case test
  asserts.
- `"shows inert an upper-case link that does not resolve"`: the answer is
  `{ok: false, reason: "unresolved", detail: "d"}`; the anchor gets
  `tcw-inert`, no `href`, and `title` `d`.

Both fail on `main` (no request is made). They also fail if `marked` drops
or alters the `TCW://` `href` (spec Risks).

Then `web/client/src/ui/shared-components.tsx`: add

```ts
/** Every anchor whose href starts with the tcw:// scheme in any case, as
 * URI schemes are case-insensitive and the server reads them so (TCW-155). */
function tcwAnchors(root: ParentNode): HTMLAnchorElement[] {
    return [...root.querySelectorAll<HTMLAnchorElement>("a[href]")].filter(
        (anchor) =>
            anchor.getAttribute("href")!.slice(0, 6).toLowerCase() === "tcw://"
    )
}
```

and use it at both selections (`:117-119`, `:143-145`; the second becomes
`container.current ? tcwAnchors(container.current) : []`). Update the comment
at `:86-89` that names the selector. Done when `pnpm test`, `pnpm lint` and
`pnpm typecheck` pass.

Then rebuild the committed bundle: `pnpm build`, and commit the changed
files under `tcw/serve/dist` with the source change. Done when
`pnpm check:build` passes (AC 9); a stale `tcw/serve/dist` fails CI.

## Step 5 — Documentation Sync

Evaluate every documentation entry (`tcw work docs`); the ones that fire:

- **Guide-Topic-Change** — `docs/guide/linking-and-validation.md`, in
  "`tcw://` addresses" (`:39`): add that the scheme is read in any case
  (`TCW://` is the same address, in commands, `tcw -C`, store locations and
  links), that what follows it is not, and that TCW always writes `tcw://`,
  so a link a move rewrites comes out in lower case. `docs/guide/cli.md`
  ("naming an object"): one sentence that an address's scheme may be written
  in any case. A search of `docs/guide`, `docs/development` and `skills/`
  (`grep -rniE 'TCW://|upper.?case|scheme'`) found no current statement that
  `TCW://` is refused; repeat it at this step and change any that has
  appeared. `docs/release-notes/v4.0.0.md:691` and
  `docs/changelogs/v4.0.0.md:706`, `:744`, `:826` record what 4.0 did and
  stay as they are.
- **Any-Code-Change** — new
  `docs/changelogs/upcoming/TCW-155-read-an-upper-case-tcw-markdown-link-in-validate-a-move-s-rewrite-and-the-web-app.md`,
  `## Changed`: `parse_address` and `is_3x_address` read the scheme in any
  case; `sort_input` no longer withholds the rename hint for it;
  `## Fixed`: `_LINK_RE` matches the scheme in any case; the web client's
  `tcwAnchors`.
- **Public-API** — new
  `docs/release-notes/upcoming/TCW-155-read-an-upper-case-tcw-markdown-link-in-validate-a-move-s-rewrite-and-the-web-app.md`:
  plain sentences: `TCW://` now works wherever `tcw://` does (commands,
  `-C`, store locations, links in validate, moves and the web app); TCW
  writes it in lower case; a store location or command written `TCW://`
  that 4.0 refused now works. `README.md` and `examples/`: no statement
  about the scheme's case; no change.
- **Skill-Driven-Component** — `skills/work/SKILL.md`,
  `skills/capabilities/SKILL.md`, `skills/taxonomy/SKILL.md`: read for how an
  address is written; they write it in lower case, which stays the form to
  teach; change only a statement that upper case is refused, if one is found.
- Not fired: Contributor-Workflow-Change, Documentation-Layout-Change,
  Jira-Change, Configuration-Key-Change, Project-Setup-Change.
- Capability record `cli/reference-a-tcw-object`'s `description.md`: add
  "The scheme is read in any case: `TCW://` names the same thing as
  `tcw://`, in commands and links alike. TCW writes it in lower case, so a
  link rewritten by a move comes out as `tcw://`."

Done when `tcw validate` in this repository reports no error and the full
suite passes with bare `pytest`.

## Verification

- Scenario 5 of the QA plan (the web app in a browser) is not covered by an
  end-to-end test; run it by hand with `tcw serve` against a scratch
  project, in the dedicated Claude Chrome profile.
- Confirm by reading `tcw/serve/records.py:346-381` that `/api/resolve` keys
  its answer by the raw URI it was sent, so the client finds the answer for
  `TCW://...` under the same key (it does, `result[uri]`).
- Run the QA plan's scenarios 1-4 and 6 by hand in a scratch project.
