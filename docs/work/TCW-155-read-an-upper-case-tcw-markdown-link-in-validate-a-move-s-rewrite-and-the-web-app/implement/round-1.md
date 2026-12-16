# Implement round 1

This item changes TCW's own code (`tcw/ids.py`, `tcw/validate.py`) and its
web client. It was worked in a separate worktree on branch `fix/TCW-155`,
made from `main` at `60b93866`, without driving the lifecycle through the
`tcw` CLI; the lead session moves the ticket. Tests were run from the
worktree's own virtual environment (`.venv`).

## What was done

1. **The shared parser reads the scheme in any case** (plan step 1).
    - Tests first. `tests/test_ids.py`: the test from commit `c05b6ba8`
      became `test_an_upper_case_scheme_is_read_as_the_address`, with the
      same three inputs; it expects `sort_input` to give exactly what the
      lower-case input gives (the object, or for `TCW://demo.path/` the same
      "names a folder, not a work item" refusal). New:
      `test_parse_address_reads_the_scheme_in_any_case` (same identifier,
      `.address()` writes `tcw://`),
      `test_upper_case_after_the_scheme_is_still_refused` (AC 5, both
      schemes), `test_a_3x_address_with_an_upper_case_scheme_is_still_3x`
      (AC 6, both schemes), and a `TCW://demo.capabilities/cli/has.dot` case
      in `test_input_naming_a_folder_that_breaks_the_rule_says_to_rename_it`
      (the rename hint `sort_input` used to withhold).
      `tests/test_run_in_folder.py`: the refusal test became
      `test_an_uppercase_scheme_is_read_as_an_address`; `tcw -C
      TCW://demo.path/ work list` exits 0 with the same output as the
      lower-case run. `tests/test_store_addresses.py`: the refusal test
      became `test_a_location_with_an_uppercase_scheme_is_read_as_the_address`;
      for each component it runs `tcw validate` once with
      `tcw://app.path/other` and once with `TCW://app.path/other`, each in
      its own project, and expects the same exit code and the same
      `<component>.path` lines (scheme and project folder aside), exactly one
      line, ending in `<root>/app/other`. Printing both runs showed each
      reporting `… is not a directory: <root>/app/other`, so the comparison
      is not between two empty lists. `tests/test_tree_move.py`: the
      upper-case value left `test_into_takes_an_object_address_and_refuses_any_other`
      and its docstring; new `test_into_reads_an_upper_case_scheme_as_the_address`
      (`TCW` and `Tcw`, each from a fresh fixture) expects the lower-case
      run's output line.
    - Run before the fix: `13 failed, 32 passed`. Every failure was the
      address refusal this item removes, for example
      `AssertionError: tcw work list: 'TCW://demo.path/' is not a tcw://
address` and `AssertionError: assert 'is not a tcw:// address' not in
'error: .tcw...unresolved\n'`; the AC 5 and AC 6 cases with an upper-case
      scheme failed because `parse_address` refused, or `is_3x_address`
      returned false, before looking past the scheme.
    - Fix in `tcw/ids.py`: `parse_address` and `is_3x_address` test
      `has_scheme(text)`; `is_3x_address` matches `_THREE_X_ADDRESS` against
      `SCHEME + text[len(SCHEME):]`, with a comment saying why not
      `re.IGNORECASE`; `sort_input` calls `_address_rename(text)` without the
      lower-case condition, and its comment says `TCW://` is read as the same
      address; `has_scheme`'s docstring says the parser reads the scheme in
      any case (RFC 3986 section 3.1) and TCW writes lower case.
    - Sweep: `grep -rn 'startswith(SCHEME)\|startswith("tcw://' tcw`, and a
      wider one for `== "tcw:`, `"tcw://" in` and patterns, found nothing
      case-sensitive outside `tcw/migrate/` (out of scope) and
      `tcw/validate.py:54` (step 2). `tcw/cli.py:68` already folds case.
    - After: `pytest tests/test_ids.py tests/test_run_in_folder.py
tests/test_store_addresses.py tests/test_tree_move.py tests/work`:
      `2086 passed, 2 skipped`. `tests/work/test_init_provision.py:80-95`
      (`tcw project new` refusing an address in any case) is unchanged and
      passes.
2. **Validate reads the link** (plan step 2).
    - Tests in `tests/test_validate.py`: `test_an_upper_case_scheme_link_is_read`
      (`TCW`, `Tcw`; AC 1) checks nothing is reported for a link to an
      existing taxonomy entry, then, with the description rewritten to name
      `nope`, one finding whose severity, place and message (scheme aside)
      equal those for the lower-case link in a second project, at severity
      `error`. `test_an_upper_case_scheme_link_in_code_is_ignored` (AC 2,
      inline code and a fenced block). The plan's change to
      `test_links_outside_code_give_positions_in_the_original_text` was made
      as a separate test, `test_links_outside_code_yield_an_upper_case_scheme_as_written`,
      because that test reads a shared fixture list (`CODE_TEXTS[3]`) used by
      other tests too.
    - Run before the fix: `3 failed, 2 passed`. The AC 1 tests failed with
      `ValueError: not enough values to unpack (expected 1, got 0)`, that is
      no finding for the dead `TCW://` link (the defect); the scanner test
      with `assert [] == ['TCW://p.wor...w://p.work/w']`. The AC 2 tests pass
      before and after, as the plan says.
    - Fix: `_LINK_RE` gains `re.IGNORECASE`, with a comment;
      `links_outside_code`'s docstring says the scheme is matched in any case
      and the address is yielded as written.
    - After: `pytest tests/test_validate.py`: `33 passed, 11 skipped` (the
      11 skips are the 2.x work tests listed in `tests/not_ported.py`, also
      skipped on `main`).
3. **A move rewrites it in lower case** (plan step 3). Reading
   `tcw/rewrite.py:339-363` confirmed the plan: `rewrite_links` goes through
   `links_outside_code` and `parse_address` and writes
   `changes[found].address()`. No code change.
    - New `test_a_move_rewrites_an_upper_case_scheme_link_in_lower_case` in
      `tests/test_tree_move.py` (AC 3): a description holding
      `[a](tcw://demo.capabilities/cli/x)` and `[b](TCW://demo.capabilities/cli/x)`;
      after `capabilities rename cli/x y` both read
      `tcw://demo.capabilities/cli/y`, the output has no
      `names demo.capabilities/cli/x, not rewritten` line, and `tcw
validate` exits 0.
    - Run against `main`'s `tcw/ids.py` and `tcw/validate.py` (checked out
      over the fix, then restored): `1 failed`, with the description still
      reading `[b](TCW://demo.capabilities/cli/x)`. My first version asserted
      `"not rewritten" not in` the output, which matched the standard closing
      line "references in other projects are not rewritten"; it was narrowed
      to the leftover-file line, and with the description assertion removed
      and `main`'s code in place, the narrowed assertion failed on
      `…description.md:1: names demo.capabilities/cli/x, not rewritten`, so
      it does see that line.
    - After: `pytest tests/test_tree_move.py tests/test_rewrite.py
tests/test_record_layout_move.py`: `86 passed`.
4. **The web app selects it** (plan step 4).
    - Tests in `web/client/src/ui/shared-components.test.tsx`:
      `renderResolved` gained a third parameter, `uri` (default the existing
      `URI`), as the plan suggests; a helper `askedUris()` checks that
      `/api/resolve` was asked once and returns the `uris` it was sent. New
      tests `resolves a link whose scheme is upper case` (the request's `uris`
      is `["TCW://p.work/x"]`, `href` is `pathFor("work", "p.work/x")`,
      `data-nav-*` set, not inert) and `shows inert an upper-case link that
does not resolve` (`tcw-inert`, no `href`, `title` `d`, no project
      badge).
    - Run before the fix: `Tests 2 failed | 22 passed (24)`; the anchors were
      never marked (`toHaveAttribute("data-nav-key", "p.work/x")` and
      `toHaveClass("tcw-inert")` timed out), because no request was made.
    - Fix in `web/client/src/ui/shared-components.tsx`: the `tcwAnchors(root)`
      helper from the plan, used at both selections; the comment on
      `markOtherProject` that named the selector now names `tcwAnchors`.
    - Rebuilt: `pnpm build` replaced
      `tcw/serve/dist/client/assets/index-UsT1jaDV.js` with
      `index-DcKRLVUh.js` and updated `index.html`; both committed with the
      source.
5. **Documentation** (plan step 5; the entries in `work.documentation`).
    - Guide-Topic-Change: `docs/guide/linking-and-validation.md`, "The rules
      both kinds share", gains a first rule: the scheme may be written in
      any case, in a command, after `tcw -C`, as a store's location and in a
      link, and TCW writes `tcw://`, so a link a rename or move rewrites
      comes out in lower case; the lower-case rule now says "before the first
      `/` after the scheme". `docs/guide/cli.md`, "Naming an object": the
      address form says the scheme may be written in any case.
      `docs/guide/web-viewer.md`: "Any `tcw://` link in a document, its
      scheme written in any case, renders as a link inside the app".
      A search (`grep -rniE` for `TCW://`, scheme and case over `docs/guide`,
      `docs/development`, `skills/`, `README.md`, `examples/`) found no
      statement that `TCW://` is refused.
    - Any-Code-Change and Public-API: a changelog entry (`## Changed`,
      `## Fixed`) and a release-notes entry (`## Fixes`) in `upcoming/`,
      named by the item's folder.
    - Skill-Driven-Component: `skills/work`, `skills/capabilities` and
      `skills/taxonomy` write addresses in lower case and say nothing about
      case; no change. README and `examples/`: no statement about the
      scheme's case; no change.
    - Not firing: Contributor-Workflow-Change, Documentation-Layout-Change,
      Jira-Change, Configuration-Key-Change, Project-Setup-Change.
    - `tcw validate` in this repository: `0 errors, 0 warnings, 0
unresolved`.
6. **QA plan, run by hand** in a throwaway project `p` under the scratch
   folder, with this worktree's `tcw`:
    - Scenario 1: `1 error, 0 warnings, 0 unresolved`, the error
      `docs/capabilities/g/source/description.md: TCW://p.capabilities/g/nope
→ no capability p.capabilities/g/nope`, exit 1.
    - Scenario 2 (link `c` in backticks): `0 errors`, exit 0.
    - Scenario 3: the rename printed `rewrote …/description.md: link
tcw://p.capabilities/g/target -> tcw://p.capabilities/g/target2, link
TCW://p.capabilities/g/target -> tcw://p.capabilities/g/target2`; the
      file then held both links in lower case.
    - Scenario 4: `capabilities show TCW://p.capabilities/g/target2` exit 0,
      `full-id: p.capabilities/g/target2`. `tcw -C TCW://p.path/
capabilities list` run inside `p`: exit 0, both capabilities listed. Run
      from the folder above `p`, it fails, and so does the lower-case
      `tcw -C tcw://p.path/` there (`needs a TCW project here to find 'p'
from`), so that is how `-C` with an address works, not this change.
    - Scenario 5 (headless Chromium through Playwright, `tcw serve --no-open`
      on a free port): `POST /api/resolve` with the two upper-case URIs
      answered under the raw keys sent, which confirms the plan's reading of
      `tcw/serve/records.py`. On `/capabilities/g/source`, links `a` and `b`
      had `href` `/capabilities/g/target2` and `data-nav-key` `g/target2`;
      clicking each opened `/capabilities/g/target2`. Link `c` had class
      `tcw-inert`, no `href`, and title `no capability p.capabilities/g/nope`.
      The server was stopped afterwards.
    - Scenario 6: `TCW://P.capabilities/g/target2 is not a tcw:// address:
the part before the first '/' is lowercase`, exit 2.

## Test result

All run just now, in the worktree:

- `pnpm test`: `Test Files 19 passed (19)`, `Tests 324 passed (324)`.
- `pnpm lint` (`eslint web --max-warnings 0`): exit 0.
- `pnpm exec tsc --noEmit`: exit 0.
- `pnpm exec prettier --check` on the two changed web files: `All matched
files use Prettier code style!`. On the changed Markdown files it flags
  `docs/guide/cli.md` and `docs/guide/linking-and-validation.md`; both
  fail it on `main` too (part of the old backlog), so it is not from this
  change.
- `pnpm typecheck` was not run as a whole: its first half is the
  whole-repository prettier check that already fails on `main`. Its intent
  is met by the two lines above, as for TCW-122 to TCW-125.
- `pnpm check:build`: exit 0, with the rebuilt bundle staged.
- Python suite, from the worktree root as CI runs it
  (`PATH="$PWD/.venv/bin:$PATH" pytest -p no:cacheprovider -rf -q`),
  started after the build was final and staged:
  `9739 passed, 118 skipped in 1145.27s (0:19:05)`, no FAILED or ERROR
  lines.

## What the plan or spec got wrong

- **Test line numbers moved.** On `60b93866`:
  `test_into_takes_an_object_address_and_refuses_any_other` is at
  `tests/test_tree_move.py:556` (plan: 537-551). The other test references
  (`tests/test_ids.py:228-237`, `tests/test_run_in_folder.py:71-75`,
  `tests/test_store_addresses.py:369-382`, `tests/test_validate.py:123` and
  `:589`, `shared-components.test.tsx:237`) and the code references
  (`tcw/ids.py:245-271`, `:383-388`, `tcw/validate.py:54`, `:104-111`,
  `tcw/rewrite.py:339-363`, `shared-components.tsx:86-89`, `:117-119`,
  `:143-145`) still match.
- **Plan step 3 points at "the test at `:383` that renames a capability
  linked from a description".** Line 383 is in AC 20's test (a folder whose
  name breaks the grammar). The same-project test that checks a rewritten
  description link is AC 15's (`test_ac15_a_taxonomy_rename_rewrites_every_reference`,
  near line 70), and it renames a taxonomy entry; AC 21's, just after
  line 383, is about a link in another project, which a move does not
  rewrite. The new test builds its own single project with a capability
  rename, as the plan's wording asks, and sits before AC 21's section.
- **Plan step 2's change to the positions test** was made as a new test
  rather than inside the existing one, which reads a fixture list shared
  with other tests.
- **The QA plan's scenario 4** has to be run inside the project:
  `tcw -C tcw://p.path/` in either case needs a TCW project in the current
  folder to find `p` from.
- **`docs/guide/linking-and-validation.md` said "TCW never rewrites stored
  Markdown"**, which `docs/guide/taxonomy-and-capabilities.md` ("Renaming
  and moving") contradicts. Since this change edits that section and adds
  that a rewritten link comes out in lower case, the sentence now says TCW
  changes such a link only when a rename or move changes the identifier it
  names, with a link to that section.

## Notes for review and qa

- `has_scheme` folds case with `casefold()`; `is_3x_address` and
  `_address_rename` cut the scheme by length, so every input with an
  upper-case scheme is checked after the scheme exactly as before.
- Link resolution in `tcw validate`, the server's `/api/resolve` and a
  move all go through `parse_address`, so none needed a change of its own;
  the step 1 to 4 tests cover each path.
- A project holding a `TCW://` link that names nothing now fails
  `tcw validate` after upgrading (the spec's S-6); the release note says so.

## Records changed

- `docs/capabilities/cli/reference-a-tcw-object/description.md`: the
  sentence the plan gives, after the folder-address sentence: the scheme is
  read in any case, `TCW://` names the same thing as `tcw://` in commands
  and links alike, and TCW writes it in lower case, so a link rewritten by a
  move comes out as `tcw://`. This is the one record `capabilities.yaml`
  declares changed; no taxonomy record changes.

## Rejections answered

None; this is the first round.

## Autonomous decisions

- The store-location test's comparison / chosen: compare the two runs'
  `<component>.path` lines with the scheme and each run's project folder
  replaced, and require exactly one line naming `<root>/app/other` / why:
  each run needs its own project folder, so the raw lines differ by path,
  and the comparison must not pass when both runs report nothing.
- The leftover-file check in the move test / chosen: assert the absence of
  the exact `names demo.capabilities/cli/x, not rewritten` text, checked
  against `main` / why: the plain words "not rewritten" also appear in the
  standard closing line, so the first version could never pass.
- An extra rename-hint case for `TCW://` in `tests/test_ids.py` / chosen:
  added / why: the plan changes `sort_input` to stop withholding that hint,
  and nothing else would show it.
- The stale "TCW never rewrites stored Markdown" sentence / chosen: correct
  it in this change / why: the section is being edited and the new rule
  next to it says a rewritten link comes out in lower case; leaving both
  would contradict.
- Browser check / chosen: headless Playwright with a throwaway project,
  not the dedicated Chrome profile the plan names / why: the brief for this
  round asks for headless Playwright and never the user's Chrome.
