# Spec — Read an upper-case TCW:// Markdown link in validate, a move's rewrite and the web app

Written in an autonomous run with no requester present. Every decision taken
in the requester's place is marked **Decision**, with its reason and the
option not taken. Code references are to `main` at `9590f123` (2026-12-15).

## Capability changes

Changed (declared in `capabilities.yaml`; no record is written at this stage):

- `tcw.capabilities/cli/reference-a-tcw-object`: the scheme of an address is
  read in any case (`tcw://`, `TCW://`, `Tcw://`), in command input, `tcw -C`,
  store locations and Markdown links alike; TCW always writes it in lower
  case, so a link a move rewrites comes out as `tcw://`.

## Reproduction

Checked on `main` with `tcw` 4.3.0, in a scratch project `p` with the
capabilities `g/target` and `g/source`, whose description is

```
See [a](tcw://p.capabilities/g/target) and [b](TCW://p.capabilities/g/target) and [c](TCW://p.capabilities/g/nope).
```

- `tcw validate`: `0 errors, 0 warnings, 0 unresolved`, exit 0. The link `c`
  names nothing and nothing says so.
- `tcw capabilities rename g/target target2`: link `a` is rewritten to
  `tcw://p.capabilities/g/target2`; link `b` is left naming
  `p.capabilities/g/target`. The rename does print
  `.../g/source/description.md:1: names p.capabilities/g/target, not rewritten`
  (the leftover-text scan, `tcw/rewrite.py:548-568`), and `tcw validate`
  afterwards still reports `0 errors`.
- The web app: not run in a browser. The code selects links with
  `a[href^="tcw://"]` (`web/client/src/ui/shared-components.tsx:118` and
  `:144`); an HTML attribute selector compares `href` values case-sensitively,
  so a `TCW://` anchor is never sent to `/api/resolve`, never resolved, and
  keeps its raw `href`, which a click hands to the browser's own handling of
  an unknown scheme. Plan step 4 writes a test that fails on `main` for this.
- Command input: `tcw capabilities show TCW://p.capabilities/g/target`,
  `tcw -C TCW://p.path/ validate` and a store location written
  `TCW://p.path/x` are each refused with `'TCW://…' is not a tcw:// address`.

## Problem

1. **The link scanner matches the lower-case scheme only.**
   `_LINK_RE = re.compile(r"\]\((tcw://[^)\s]+)\)")` (`tcw/validate.py:54`)
   is used by `links_outside_code` (`:104-111`), which is the one reader of
   Markdown links for validate (`:556`) and for a move's rewrite
   (`rewrite_links`, `tcw/rewrite.py:339-363`). A `](TCW://...)` link is not
   seen by either.
2. **The web app selects the lower-case scheme only**
   (`shared-components.tsx:118`, `:144`).
3. **The shared address parser refuses an upper-case scheme.** `has_scheme`
   (`tcw/ids.py:245-251`) already recognises the scheme in any case, so that
   command input, `tcw -C` and store locations tell an address from a folder;
   but `parse_address` (`:268-271`) then accepts only the lower-case scheme
   and refuses the rest with `'TCW://…' is not a tcw:// address`. So the one
   parser every reader of an address goes through (`sort_input` `:382-389`,
   `tcw -C` `tcw/cli.py:577-601`, store locations `tcw/store/fs.py:4050`,
   `:4129`, `tcw/config.py:500`, `--into` `tcw/move.py:180-182`,
   `tcw/validate.py:303`, `:1036`, the server's `/api/resolve` through
   `resolve_address`) refuses it, while Markdown links ignore it. The 3.x
   address detector `is_3x_address` (`tcw/ids.py:254-260`) also tests the
   lower-case scheme only.
4. **What commit `c05b6ba8` decided.** The request says 4.0 "made command
   input accept an upper-case scheme". It did not: `c05b6ba8` (TCW-118's
   combined review) found that `TCW://…` given as an object fell through to
   the id-path branch and was told to rename a folder named `TCW:` by hand,
   and replaced that misleading message with the address refusal
   (`sort_input` now calls `has_scheme`). Its message and its test
   (`tests/test_ids.py:228-237`) record that a misleading message was
   fixed; they record no decision that an upper-case scheme must be refused
   rather than read. Both advisors consulted for this spec read it the same
   way.
5. **Sweep.** Every other place that finds a TCW address in text was
   checked (`grep` for `tcw://`, `SCHEME` and `startswith` over `tcw/` and
   `web/client/src`): the 3.x link scanners used by `tcw migrate`
   (`tcw/migrate/legacy.py:519`, `tcw/migrate/references.py:171`) are also
   case-sensitive, and are out of scope (3.x never read `TCW://` either, and
   migration runs once). The web editor's link suggestions while typing
   (`model/reference-search.ts:285`) look for `tcw://`; offering suggestions
   is not reading a link, and is out of scope. `tcw project new`'s
   `--<axis>-path` check (`tcw/cli.py:64-71`) already matches the scheme in
   any case, and refuses every address there whatever its case, because a
   project being created cannot yet be found; it needs no change.

## Goals

1. An upper-case `TCW://` is read as an address everywhere TCW reads one:
   command input, `tcw -C`, store locations, and Markdown links in validate,
   a move's rewrite and the web app.
2. All of these agree, because they go through the one shared parser.
3. TCW writes the scheme in lower case: a link a move rewrites comes out as
   `tcw://…`, whatever case it was written in.

## Non-goals

- Upper-case letters after the scheme (project ID, namespace), which are
  refused today and stay refused.
- Rewriting existing upper-case links to lower case when nothing else about
  them changes. Only a link a move rewrites (because its target moved) is
  written anew, and so in lower case.
- Reference-style links (`[x]: tcw://...`) and autolinks (`<tcw://...>`),
  which no reader handles in any case today.
- The 3.x link scanners of `tcw migrate`, and the web editor's suggestions.
- `tcw project new`'s refusal of an address as a store path (Problem 5).

## Design

**[SIGNIFICANT] Decision: the scheme is read in any case, everywhere, and
written in lower case.** The request offers two outcomes; this spec takes
outcome 1 (read `TCW://` as a link).

- *Why.* URI schemes are case-insensitive: RFC 3986 section 3.1 says so, and
  recommends that a reader accept upper case and that a writer produce lower
  case. Commit `c05b6ba8` only replaced a misleading "folder named `TCW:`"
  message with a refusal and records no decision that upper case must be
  refused (Problem 4). The concern behind refusing was consistency: a link
  that validate accepts but a command refuses. Changing the one shared parser
  meets that concern, because commands and links then accept the same text.
- *Option not taken (outcome 2, refuse and report).* Keep `parse_address`
  refusing, have `_LINK_RE` and the web app find `TCW://` links only so they
  can be reported and drawn inert, and give the refusal a clearer message.
  It is consistent too, and slightly smaller, but it refuses text the
  standard says is the same address, and it is not what the request asked
  for first.

The design:

1. **The shared parser accepts the scheme in any case.** In `tcw/ids.py`,
   `parse_address` (`:268-271`) tests `has_scheme(text)` instead of
   `text.startswith(SCHEME)`; everything after the scheme is checked
   exactly as today (the part before the first `/` must still be lower case,
   `:280-283`). The `FullId` or `FolderAddress` it returns is the same as for
   the lower-case form, and its `address()` writes `tcw://`. `is_3x_address`
   (`:254-260`) uses `has_scheme` too, and matches `_THREE_X_ADDRESS`
   (`:63`) against the text with its scheme put in lower case
   (`SCHEME + text[len(SCHEME):]`), not with `re.IGNORECASE`, because the
   axis letter after it (`T`, `C` or `W`) must stay upper case. So
   `TCW://T/x` is still told apart as a 3.x reference rather than as a
   malformed 4.x one. In `sort_input`
   (`:388`), the rename hint is no longer withheld for an upper-case scheme
   (`_address_rename(text) if text.startswith(SCHEME)` becomes
   `_address_rename(text)`), and `_address_rename` (`:441`) already strips
   the scheme by length, so it works for either case. `has_scheme`'s
   docstring says the parser now reads the scheme in any case.
   Every caller listed in Problem 3 then accepts `TCW://` with no change of
   its own; `tcw/cli.py`'s `tcw -C` handling (`:577-601`) already calls
   `has_scheme` and then `parse_address`.
2. **Validate finds the link.** `_LINK_RE` (`tcw/validate.py:54`) matches the
   scheme in any case (`re.IGNORECASE`; the rest of the pattern holds no
   letters). The link then reaches `resolve_address` (`tcw/refs.py:53`),
   which now parses it, and is checked like any other link: an error if it
   names nothing, `unresolved` if its project is not on this machine.
3. **A move rewrites it, in lower case.** `rewrite_links`
   (`tcw/rewrite.py:339-363`) already goes through `links_outside_code` and
   `parse_address`, and writes `changes[found].address()` (`:348`), the
   canonical lower-case address. So once Designs 1 and 2 are in, a
   `[b](TCW://p.capabilities/g/target)` link is rewritten to
   `[b](tcw://p.capabilities/g/target2)`; confirmed by reading the code, and
   pinned by a test. No change to `tcw/rewrite.py`. A `TCW://` link that
   already names the new object is left as written (`kind == "done"`).
4. **The web app selects it.** Both selections in `Markdown`
   (`shared-components.tsx:117-119`, `:143-145`) go through one helper,
   `tcwAnchors(root)`, that returns the anchors whose `href` attribute starts
   with `tcw://` in any case, compared in script
   (`href.slice(0, 6).toLowerCase() === "tcw://"`) rather than with the CSS
   `i` flag, so the test environment's selector engine does not decide it.
   The anchor's raw `href` goes to `/api/resolve` unchanged; the server keys
   its answer by that raw text (`tcw/serve/records.py:357-381`) and, through
   the shared parser, now resolves it, so the existing branches make it a
   working link, an other-project link or an inert one exactly as for
   `tcw://`. The comment at `:86-89` that names the selector is updated. The
   committed build under `tcw/serve/dist` is rebuilt and must pass
   `pnpm check:build`.

## Abstraction litmus test

No new operation. Design 1 widens what the shared address parser accepts;
Design 2 widens a text pattern; Design 4 changes which anchors the viewer asks
about. None touches a backend or a store interface, and any store, filesystem
or not, receives the same parsed identifier as before.

## Use cases

- **UC-1 to UC-5** (every setup): addresses are parsed by the one function in
  all of them, so the behaviour is the same in each: `TCW://` is read as
  `tcw://`.
- **UC-6** (a project not on this machine): an upper-case link into a missing
  project is now `unresolved`, as the lower-case one is, rather than ignored.
- **S-6** (unattended runs, CI): a project holding a `TCW://` link that names
  nothing passes `tcw validate` today and will fail it after upgrading; that
  is the fix. A `TCW://` link that names something keeps passing.
- **S-9** (upgrades): no file format or key changes. A store location or
  `tcw -C` target written `TCW://`, refused before, now works; an older `tcw`
  reading the same configuration still refuses it.
- **S-3** (backend): Markdown in stores is files in both modes; Jira mode
  checks a work item's documents the same way.

Checklist: 1 — no lookup added. 2 — a move writes lower case, as it already
does for every link it rewrites. 3 — no new cross-project read. 4 — passes the
litmus test; same for files and Jira. 5, 6 — no person or harness assumption.
7 — nothing stops halfway. 8 — a project with no such address sees no change.
9 — none. 10 — tests cover the parser, `tcw -C`, a store location, `--into`,
validate, a move, and the web app.

## Acceptance criteria

1. In a project `p` with capabilities `g/target` and `g/source`, where
   `g/source`'s `description.md` holds `[b](TCW://p.capabilities/g/target)`,
   `tcw validate` reports nothing for that link; with
   `[c](TCW://p.capabilities/g/nope)` it reports an error for `c` exactly as
   for `tcw://p.capabilities/g/nope`. The same for `Tcw://`.
2. The same links inside inline code or a fenced block are not reported.
3. `tcw capabilities rename g/target target2` rewrites
   `[b](TCW://p.capabilities/g/target)` to
   `[b](tcw://p.capabilities/g/target2)` (lower case), rewrites a lower-case
   link to the same object the same way, and no longer lists the file as
   `names p.capabilities/g/target, not rewritten`.
4. `tcw capabilities show TCW://p.capabilities/g/target` shows the capability
   (exit 0) and prints its full identifier as `p.capabilities/g/target`.
   `tcw -C TCW://p.path/ validate` runs in `p`. A store location written
   `TCW://p.path/other` is read as the folder address `tcw://p.path/other`.
   `capabilities move … --into TCW://p.capabilities/work` behaves as with
   `tcw://`.
5. Upper case after the scheme is still refused: `tcw://P.capabilities/x`
   and `TCW://P.capabilities/x` each give
   `… the part before the first '/' is lowercase`.
6. A 3.x address with an upper-case scheme, `TCW://T/x`, is reported as a
   TCW 3.x reference, as `tcw://T/x` is.
7. In the web app's `Markdown` component with `resolveLinks`, a source
   holding `[the epic](TCW://p.work/x)` sends `TCW://p.work/x` to
   `/api/resolve`, and on an `ok` answer the anchor gets the app's route as
   its `href`; on an `unresolved` answer, class `tcw-inert` and the detail as
   its `title`.
8. A lower-case address behaves as before everywhere (the existing tests in
   `tests/test_validate.py`, `tests/test_tree_move.py`, `tests/test_ids.py`
   and `web/client/src/ui/shared-components.test.tsx` that use `tcw://` pass
   unchanged).
9. `pnpm check:build` passes: `tcw/serve/dist` matches the rebuilt client.

## Risks

- **Tests that assert the refusal.** Commit `c05b6ba8`'s test
  (`tests/test_ids.py:228-237`) and the tests that pin the same refusal
  for `tcw -C` (`tests/test_run_in_folder.py:71-75`), a store location
  (`tests/test_store_addresses.py:369-382`) and `--into`
  (`tests/test_tree_move.py:537-551`) are rewritten to assert acceptance
  (plan step 1). `tests/work/test_init_provision.py:80-95` (`tcw project new`
  refusing an address in any case) is unchanged.
- **A `TCW://` value that was silently harmless now does something.** A store
  location or link written that way, refused or ignored before, is now
  followed. Intended; this repository has no such text outside its tests and
  historical notes (checked with `grep -rnE '(TCW|Tcw)://'`).
- **The web app's Markdown renderer might alter an unknown scheme's `href`.**
  `marked` keeps it today for `tcw://`; plan step 4's test renders a
  `TCW://` link and fails if the `href` is changed or dropped.

## Autonomous decisions

- Question: should an upper-case `TCW://` scheme be read as an address, or
  refused and reported? / Advisor 1 (a separate Opus agent) said: report it,
  for consistency with how commands refuse it today and because it is the
  smaller change, while noting that commit `c05b6ba8` shows no deliberate
  intent to refuse. / Advisor 2 (Codex) said: accept it everywhere and write
  lower case, following RFC 3986, with consistency achieved by changing the
  shared parser. / Chosen: accept everywhere, write lower case. / Why:
  Codex's argument answers Opus's consistency concern (commands and links
  change together through one parser), and it matches the standard and the
  request's first outcome.

## QA plan (to post)

QA plan

**What changed.** A TCW address written with an upper-case scheme, such as
`TCW://p.capabilities/x`, used to be ignored in Markdown links (by
`tcw validate`, renames and moves, and the web app) and refused in commands.
It is now read exactly like `tcw://…` everywhere, and whenever TCW writes an
address, such as when a move rewrites a link, it writes `tcw://` in lower
case.

**Environment.** This branch's `tcw` installed; an empty git repository made
a TCW project with `tcw project new --id p`; a browser for scenario 5. No
accounts.

**Scenarios.**

1. `echo about | tcw capabilities add g/target --status Supported`, then
   `printf 'See [a](tcw://p.capabilities/g/target) and [b](TCW://p.capabilities/g/target) and [c](TCW://p.capabilities/g/nope).\n' | tcw capabilities add g/source --status Supported`.
   Run `tcw validate`. Expected: one error, for `c` (it names nothing);
   nothing for `a` or `b`; exit code 1.
2. Put the `c` link inside backticks instead. Expected: `tcw validate`
   reports nothing; exit 0.
3. `tcw capabilities rename g/target target2`, then open
   `g/source`'s `description.md`. Expected: both `a` and `b` now read
   `tcw://p.capabilities/g/target2`, in lower case.
4. From inside `p`, run `tcw capabilities show TCW://p.capabilities/g/target2`
   and `tcw -C TCW://p.path/ capabilities list`. Expected: both work, exit 0.
   (`-C` with an address needs a TCW project in the current folder to find
   `p` from, in either case, so run it inside `p`, not the folder above.)
5. `tcw serve`, open `g/source`. Expected: links `a` and `b` both open the
   capability; a `TCW://` link to something missing is shown greyed out
   with the reason as its tooltip.
6. `tcw capabilities show TCW://P.capabilities/g/target2`. Expected: refused,
   saying the part before the first `/` is lower case.

**Not tested.** `tcw migrate`'s 3.x link reading (unchanged).
