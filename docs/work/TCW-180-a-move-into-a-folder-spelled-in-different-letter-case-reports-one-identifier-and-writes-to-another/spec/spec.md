# Spec — A move `--into` a folder spelled in different letter case reports one identifier and writes to another

## Capability changes

Changed (declared in `capabilities.yaml`; no new or removed capability):

- `tcw.capabilities/work/move-a-work-item` gains one sentence: a destination
  naming an existing folder in other letter case is refused, naming the
  folder as it is spelled.

`tcw.capabilities/taxonomy/rename-or-move-a-term` and
`tcw.capabilities/capabilities/rename-or-move-a-capability` are not changed:
each already says it "follows the same rules as moving a work item" and links
to that capability, so the one added sentence covers all three. No taxonomy
term changes.

## Reproduction

Run on 2026-12-01 with the checkout at `e47ec0e0` (`tcw 4.1.2`, which imports
from this checkout), on macOS, whose disk ignores letter case, in a scratch
project made with `tcw project new --id demo`. Taxonomy: `invoice` holding
`invoice/refund`, `ledger`, `pay` (all made by `tcw taxonomy add`, so spelled
in lower case). Capabilities: `Auth`, `Cli`, `Web` (made by
`tcw capabilities add Auth` and so on, so spelled as typed). Work: three items.
Each command was run from a clean commit and the tree reset afterwards.

**Capabilities: the identifier printed is not the one on disk.**

```
$ tcw capabilities move Cli --into auth
moved docs/capabilities/Cli to docs/capabilities/auth/Cli
.../docs/capabilities/Auth/Cli/tcw-capability.yaml:2: names demo.capabilities/Cli, not rewritten
references in other projects are not rewritten; tcw validate there reports them: pass on the identifiers above
demo.capabilities/Cli -> demo.capabilities/auth/Cli
exit 0
$ ls docs/capabilities
Auth  Web
$ tcw capabilities list
demo.capabilities/Auth
demo.capabilities/Auth/Cli
demo.capabilities/Web
```

**Taxonomy: the same, and references are rewritten to an identifier that does
not exist.** With `docs/capabilities/Web/description.md` holding
`See [cli](tcw://demo.capabilities/Cli) and [ledger](tcw://demo.taxonomy/ledger).`:

```
$ tcw capabilities move Cli --into auth
rewrote docs/capabilities/Web/description.md: link tcw://demo.capabilities/Cli -> tcw://demo.capabilities/auth/Cli
...
$ tcw taxonomy move ledger --into INVOICE
rewrote docs/capabilities/Web/description.md: link tcw://demo.taxonomy/ledger -> tcw://demo.taxonomy/INVOICE/ledger
moved docs/taxonomy/ledger to docs/taxonomy/INVOICE/ledger
demo.taxonomy/ledger -> demo.taxonomy/INVOICE/ledger
exit 0
$ tcw validate
2 errors, 2 warnings, 0 unresolved
error: docs/capabilities/Web/description.md: tcw://demo.capabilities/auth/Cli → no capability demo.capabilities/auth/Cli
error: docs/capabilities/Web/description.md: tcw://demo.taxonomy/INVOICE/ledger → no taxonomy entry demo.taxonomy/INVOICE/ledger
```

(The two warnings are TCW-121's: a move never sets `parent:`.) The same two
moves spelled as on disk (`--into Auth`, `--into invoice`) rewrite the links
correctly and `tcw validate` reports no error.

**Taxonomy: a refusal names the path as typed.**

```
$ tcw taxonomy move invoice/refund --into Invoice
tcw taxonomy move: docs/taxonomy/Invoice/refund already exists
exit 3
```

**A rule of `--into` is skipped.** A missing folder inside an object's folder
is refused when the object is spelled as on disk, and allowed when it is not:

```
$ tcw taxonomy move pay --into invoice/stuff
tcw taxonomy move: invoice/stuff: invoice/stuff would be a folder inside an object's folder that is not an object
exit 2
$ tcw taxonomy move pay --into INVOICE/stuff
created docs/taxonomy/INVOICE/stuff/
moved docs/taxonomy/pay to docs/taxonomy/INVOICE/stuff/pay
demo.taxonomy/pay -> demo.taxonomy/INVOICE/stuff/pay
exit 0
$ tcw validate
1 error, 0 warnings, 0 unresolved
error: docs/taxonomy/invoice/stuff: is not a child object of demo.taxonomy/invoice: it has no tcw-taxonomy.yaml; give it one, or move it into resources/
```

**Work: organising folders and item folders alike.**

```
$ tcw work move 2026-12-01-alpha-thing --into Archive
created docs/work/Archive/
demo.work/2026-12-01-alpha-thing -> demo.work/Archive/2026-12-01-alpha-thing
$ tcw work move 2026-12-01-beta-thing --into archive
moved docs/work/2026-12-01-beta-thing to docs/work/archive/2026-12-01-beta-thing
demo.work/2026-12-01-beta-thing -> demo.work/archive/2026-12-01-beta-thing
exit 0
$ tcw work move 2026-12-01-gamma-thing --into ARCHIVE/2026-12-01-Alpha-Thing
demo.work/2026-12-01-gamma-thing -> demo.work/ARCHIVE/2026-12-01-Alpha-Thing/2026-12-01-gamma-thing
exit 0
$ tcw work list
demo.work/Archive/2026-12-01-alpha-thing
demo.work/Archive/2026-12-01-alpha-thing/2026-12-01-gamma-thing
demo.work/Archive/2026-12-01-beta-thing
```

**A disk that respects letter case** (Linux, and the CI runners,
`.github/workflows/test.yml:53`, `ubuntu-latest`) was not run. By the code
(Problem, below), `tcw capabilities move Cli --into auth` there makes a new
folder `auth` beside `Auth`, prints `demo.capabilities/auth/Cli`, and that
identifier is then true on that machine. The two folders differ only in case,
which TCW-114 Design 5.4 (c) says must never exist: a clone of that repository
on macOS or Windows cannot even check both out.

### Why capability folders keep their letter case and taxonomy folders do not

`tcw taxonomy add <name>` makes the folder from the name through `slugify`
(`tcw/store/fs.py:2500`), which lower-cases it (`tcw/store/base.py:1649-1650`),
and an explicit `--slug` must already be in that form (`is_slug`,
`tcw/store/base.py:1653-1656`). `tcw capabilities add <path>` uses the path as
given (`tcw/store/fs.py:3142`, `_safe_store_id`, then `self.root / path` at
`:3159`), so `Auth` stays `Auth`. A taxonomy folder can still carry capitals:
`rename` and `move --into` accept any id-part (`ID_PART`, `tcw/move.py:122`
and `:199`), which is how `INVOICE` came to be written above.

## Problem

All three `move` commands run `move_object` in `tcw/move.py`
(`tcw/move.py:360-373`), whose check b for a move is `_moved_to`
(`tcw/move.py:152-230`). It walks down the parts of the `--into` id-path, and
for each decides whether the folder exists by its exact spelling
(`tcw/move.py:216`):

```python
exists = (folder / part).is_dir() and exact_child(folder, part) is True
```

`exact_child` (`tcw/object_folders.py:95-108`) lists the folder and returns
`True` for an entry spelled exactly as given, the entry's own spelling when
one differs only in letter case, and `False` when there is none. `_moved_to`
reads only `is True`, so a part that matches an existing folder only when case
is ignored is treated as missing, that is, as a new organising folder. Three
things follow:

1. **The new id-path keeps the typed spelling** (`tcw/move.py:227`,
   `new = f"{joined}/{last}"`). Every later step uses it: check c,
   `_check_free` (`tcw/move.py:253-264`); the reference rewrite, which writes
   the new identifiers into links and fields; the Jira backend, which sets
   each moved ticket's `TCW Item` from the new id-path
   (`tcw/work/jira/backend.py:1279-1280`; reasoned from the code, not run);
   and the printed `<old> -> <new>` lines.
2. **What the disk then does depends on the disk.**
   `move_object_folder` makes each part that `is_dir()` says is missing
   (`tcw/object_folders.py:526-527`), then renames the object's folder into
   place (`:530`). On a disk that ignores case, `is_dir()` finds `Auth` for
   `auth`, so nothing is made and the folder lands inside `Auth`: the record
   and the printed identifier disagree. On a disk that respects case, `auth`
   is made beside `Auth`.
3. **The rules for `--into` are checked against the wrong answer.**
   `in_object` (`tcw/move.py:226`) is false after a part that was not found
   by its exact spelling, so the next part is not checked against "a folder
   inside an object's folder that is not an object" (`:222-224`), nor a fixed
   folder (`:212-213`). That is how `INVOICE/stuff` was allowed above.

The misleading refusal is the same cause: for `invoice/refund --into
Invoice`, `_check_free` lists `docs/taxonomy/Invoice`, which a disk that
ignores case opens as `invoice`, finds `refund` spelled exactly, and names the
path it built from the typed spelling (`tcw/move.py:258-264`).

TCW-118 fixed the rename half of this (commit `2b3036c0`): `_check_free` names
the entry as spelled on disk when the new last part differs from it only in
case (`tcw/move.py:260-264`), pinned by
`test_a_rename_onto_a_case_variant_names_the_folder_as_spelled`
(`tests/test_tree_move.py:94-101`). A rename's folder above is always the
object's own, exactly spelled; a move's folders above come from what the user
typed, and nothing checks their spelling.

## Goals

1. A `tcw taxonomy move`, `tcw capabilities move` or `tcw work move` whose
   `--into` names, at any depth, a folder that exists only in other letter
   case is refused before anything is written, with exit 3, and the message
   names that folder as it is spelled on disk.
2. The outcome is the same on a disk that ignores letter case and on one that
   respects it.
3. A move whose `--into` is spelled as on disk behaves exactly as today.

## Non-goals

- What a move does to `parent:` (TCW-121).
- Resolving a mistyped part to the spelling on disk and going ahead (see
  Decisions, 1).
- Letter case anywhere but a move's destination. In particular the creators,
  `tcw capabilities add`, `tcw taxonomy add` and the web app's create routes,
  which the sweep below found to have the same class of defect: they are a
  separate item (Notes).
- The rename path, already fixed by TCW-118.
- The mentions list printing absolute paths and flagging an object's own
  `name:` (seen in the reproduction, `tcw/rewrite.py:488-508`): unrelated to
  case, and it happens with correct spelling too.

## Design

In `_moved_to`'s walk down the destination (`tcw/move.py:210-226`), after the
fixed-folder and reserved-name checks of a part and before the tracker-key
check, ask `exact_child` once and act on all three of its answers:

```python
found = exact_child(folder, part)
if isinstance(found, str):
    raise Refused(f"{part!r} in {into} is spelled {found} here "
                  f"({shown(folder / found)}); letter case counts in an "
                  f"id-path, so give it as {found}")
exists = found is True and (folder / part).is_dir()
```

`Refused` (exit 3) and `shown` are already imported (`tcw/move.py:28`, `:33`).
The rest of the walk is unchanged, and now runs on the exact answer, so
`in_object` and the checks that depend on it are correct for every part that
gets past the new refusal.

Why this is enough:

- Every part of `<P>` that reaches `move_object_folder` is either spelled
  exactly as an existing folder or matches no entry at all. So the new
  id-path, the printed lines, the rewritten references, the Jira `TCW Item`
  values and the folder on disk all agree.
- The decision reads only the folder's listing (`os.listdir`, inside
  `exact_child`), never the disk's own lookup, so a disk that ignores case and
  one that respects it reach the same answer from the same folders.
- `_check_free` needs no change. Its `under` is now exactly spelled, so its
  "already exists" message names the path as on disk; the reproduction's
  `--into Invoice` case is stopped earlier by the new refusal, which names
  `docs/taxonomy/invoice`.
- An `--into` given as a full identifier or an object address is reduced to
  an id-path before the walk (`tcw/move.py:170-186`), and a Jira key to its
  item's folder as found on disk (`:187-194`), so the one check covers every
  form.
- On a disk that respects case, a store that already holds both `auth` and
  `Auth` (made by hand) lets `--into auth` through: `exact_child` returns
  `True` for an exact match before looking at others
  (`tcw/object_folders.py:105-106`). That is correct: the id-path names one
  existing folder exactly. `tcw validate` is where such a pair is reported.

**Sweep.** Every move of every store goes through `move_object` (callers:
`add_tree_commands`, `tcw/move.py:488-505`, and `tcw/work/cli.py:557-567`),
and nothing else in `tcw/` calls it or `move_object_folder` except the three
backends' `move` methods it drives (`tcw/store/fs.py:2061`,
`tcw/work/fs_backend.py:518`, `tcw/work/jira/backend.py:1328`). The web app
has no move or rename route (`grep` of `tcw/serve/` for `move_object`,
`--into` and `rename` finds none). So this one change covers every move.

The sweep was widened to every command that resolves a user-typed path to a
folder, and run in the scratch project:

- `tcw capabilities add login --parent auth`, `tcw taxonomy add Partial
  --parent INVOICE` and `tcw work new Delta --parent 2026-12-01-ALPHA-THING`
  are refused with exit 4, and the first two name the folder as spelled. Not
  affected.
- `tcw capabilities rename Cli CLI` is refused naming `docs/capabilities/Cli`
  (TCW-118). Not affected.
- **`tcw capabilities add auth/login`, with `Auth` on disk, writes
  `docs/capabilities/auth/login/...` and then crashes with a Python traceback**
  (`AttributeError: 'NoneType' object has no attribute 'origin'`,
  `tcw/capabilities/cli.py:113`), leaving the record in `Auth/login`.
  `FsCapabilitiesStore.add` checks only `d.exists()` (`tcw/store/fs.py:3162`),
  which on a disk that respects case would also let `tcw capabilities add
  AUTH` make a folder beside `Auth`. This is the same class of defect in a
  creator, outside this item's request (its "Out of scope" names case
  handling anywhere but a move's destination), and is left for a separate
  item (Notes).

### Decisions made without the requester

This item was specified in an autonomous run with no one to ask. Each choice
below is the one taken, and the assumption behind it.

1. **Refuse, do not resolve.** The request leaves open "refuse, or resolve to
   the spelling on disk". Refusing is chosen: id-paths are case-sensitive
   (TCW-110 Design 1.1), and every other place TCW meets a name typed in other
   letter case refuses and names the spelling (`--parent` on all three axes,
   `tcw work show`, the rename of TCW-118). Resolving silently would make
   `--into auth` and `--into Auth` the same on every disk, which is the
   case-insensitive behaviour TCW rejects elsewhere, and on a disk that
   respects case it would decide for the user which of two intended folders
   they meant. Assumed: one more keystroke after a clear message costs less
   than an identifier the user did not type.
2. **Exit 3, not 2.** The other `--into` refusals in `_moved_to` are usage
   errors (exit 2): the text itself breaks a rule. This one is turned down by
   what is on disk, as TCW-114 Design 5.4 (c)'s case-ignoring "already exists"
   is (exit 3, "a legal request that a rule or a gate turned down; nothing
   changed", `tcw/exit.py:13`). The request's constraints also name 3.
3. **Exact wording:** `'<part>' in <into> is spelled <on-disk> here
   (<path on disk>); letter case counts in an id-path, so give it as
   <on-disk>`. It follows the shape of the walk's other messages
   (`'<part>' in <into> ...`), names the folder as on disk with its path as
   the request asks, and says why, since "is spelled" alone could read as a
   typo warning that the command then ignored.
4. **Checked after the reserved-name and fixed-folder checks, before the
   tracker-key check.** So `--into Resources` or `--into <item>/Spec` keep
   their present exit-2 messages, which already explain the problem
   (reserved names are compared ignoring case, `tcw/object_folders.py:80-81`).
5. **Applies to a matching file as well as a folder.** `exact_child` lists
   every entry. An entry that is a file named like the part in other case
   would make `os.mkdir` fail on a disk that ignores case, so refusing it
   before any write is right. (Its wording was changed at implement: see
   "Settled by the advisors at implement".)
6. **One capability record changes**, `work/move-a-work-item`, because the
   term's and the capability's records defer to it for the rules (see
   Capability changes).
7. **The creators' defect is a separate item**, not folded in, because the
   request's proposed scope excludes it and it is in different code
   (`FsCapabilitiesStore.add`, and a traceback in the CLI) with its own tests.

### Settled by the advisors at implement

Two advisors (Codex and a second agent) were asked the three open questions
and agreed with every lean above: refuse rather than resolve (1), exit 3 (2),
and the new check after the reserved-name and fixed-folder checks (4); the
second advisor showed that the other order would answer `--into Spec` with
"give it as spec" and then refuse that retry as a reserved name. They added
three refinements, which differ from the Design above as follows:

- **The case variant is detected from the listing alone.** `exact_child` is
  asked before, and independently of, `is_dir()`, so a disk that respects
  case also refuses `--into auth` beside `Auth` rather than taking it for a
  new folder. (The Design's code already did this; it is now stated as a
  requirement.)
- **A matching file gets other words.** Decision 5 keeps the refusal for a
  file, but "give it as <X>" would send the user to a retry that also fails,
  at `mkdir`. When the entry is not a folder the message is instead
  `'<part>' in <into> differs only in letter case from the file <X> here
  (<path>); a folder cannot be made beside an entry whose name differs from
  it only in letter case`. Pinned by
  `test_into_a_file_spelled_in_other_letter_case_is_refused_without_a_retry`.
- **"Matches `--parent`" holds for refusing, not for the exit code.**
  Decision 1 cites `--parent` as a place that already refuses a name typed in
  other letter case; `--parent` refuses with exit 4 (not found), while this
  check uses exit 3 for the reason Decision 2 gives.

## Abstraction litmus test

No new operation, and no operation changes. The check reads the listing of
folders in the active project's own store, which is the repository's
technical record in both modes ("Who owns this fact: the repository"), and
it runs in the model's checks before any backend or store `move` is called.
So it holds the same for the files backend, the Jira backend and the tree
stores, and a Jira-backed move is refused before any ticket is read or set.

## Use cases

Dimensions touched: which disk a checkout is on (S-4, other machines and CI),
which backend keeps the work (S-3), and the messages a person or agent reads
(S-2).

- **UC-1, UC-3, UC-4** (a project's own terms, capabilities and items, in one
  repository, a monorepo, or a store in another repository): a mistyped case
  in `--into` is refused as described; the store's own folders are listed
  wherever the store lives, so where it is changes nothing.
- **S-4** (copies of a checkout on other machines, CI): this is the case the
  defect hurts most. Today a macOS clone and a Linux clone of the same
  repository reach different results from the same command. After the change
  both refuse the same move with the same message, because the decision reads
  the listing, not the disk's lookup. The tests run on both: macOS locally,
  `ubuntu-latest` in CI (`.github/workflows/test.yml:53`).
- **UC-5, S-3** (work kept in Jira): the refusal is in check b, before check h
  and before any Jira request, so no ticket's `TCW Item` is set to a
  wrongly spelled identifier. Same words as the files backend.
- **UC-2, UC-6, UC-7** (inherited objects, a project not on this machine):
  unchanged. Inherited objects have no folder in this store, so the listing
  never holds them; the check needs no other project, and runs before check g,
  which may still stop a real move with exit 7.
- **S-2** (harness): the CLI prints the message, so Claude Code, Codex and Pi
  see the same words.
- **S-8** (half-finished): the refusal comes before any write, so there is
  nothing to finish.
- **S-9** (versions): no file format or key changes.
- UC-8, S-1, S-5, S-6, S-7, S-10, S-11: not affected; nothing in the change
  reads configuration, people, other families or version control.

Checklist: it looks only in the active project's own store (1); touches only
the active project's objects, as before (2); reads no other project (3);
passes the litmus test and behaves the same for files and Jira (4); assumes no
person (5); needs no harness feature (6); stops before writing (7); costs a
single project nothing but one directory listing per `--into` part, which the
walk already made (8); changes no format (9); and is tested on the disks it
claims, by running the same tests on macOS and in Linux CI (10). No new setup
was found, so `docs/use-cases.md` is not changed.

## Acceptance criteria

"Unchanged project" below means: the list of every file and folder under the
project root (excluding `.git`), as `Path.rglob` reports their names, and the
bytes of every file, are the same before and after the command.

1. In a project whose capabilities store holds `Auth` and `Web`,
   `tcw capabilities move Web --into auth` exits 3; its standard error holds
   `'auth' in auth is spelled Auth here (docs/capabilities/Auth); letter case
   counts in an id-path, so give it as Auth`; its standard output is empty;
   and the project is unchanged.
2. In a project whose taxonomy store holds `invoice`, `invoice/refund`,
   `vocab` and `pay`:
   a. `tcw taxonomy move vocab --into INVOICE` exits 3, naming
      `'INVOICE' in INVOICE is spelled invoice here (docs/taxonomy/invoice)`;
   b. `tcw taxonomy move vocab --into demo.taxonomy/Invoice` exits 3, naming
      `'Invoice' in demo.taxonomy/Invoice is spelled invoice here`;
   c. `tcw taxonomy move pay --into INVOICE/stuff` exits 3, naming
      `'INVOICE' in INVOICE/stuff is spelled invoice here`;
   d. `tcw taxonomy move invoice/refund --into Invoice` exits 3, naming
      `docs/taxonomy/invoice`, and its standard error does not hold
      `docs/taxonomy/Invoice/refund`;
   and after each the project is unchanged.
3. In a files-backend work store holding items `E` and `B` and an empty
   organising folder `Archive`: `tcw work move B --into <E in upper case>`
   and `tcw work move B --into archive` each exit 3 with the message of
   criterion 1's shape, naming `E` and `Archive` as spelled; the project is
   unchanged.
4. In a Jira-backed project with items `TCW-1-e` and `TCW-2-a`,
   `tcw work move TCW-2 --into TCW-1-E` exits 3 naming `TCW-1-e`, makes no
   `PUT` request, and leaves the ticket's `TCW Item` at its old value and the
   item's folder where it was.
5. Criteria 1 to 4 hold, by the same tests, on a disk that ignores letter
   case (macOS, run locally) and one that respects it (`ubuntu-latest` in CI):
   none of the new tests is skipped on either.
6. Moves spelled as on disk behave as today: `tcw capabilities move Web
   --into Auth` exits 0, prints `demo.capabilities/Web ->
   demo.capabilities/Auth/Web`, and the folder is listed as
   `docs/capabilities/Auth/Web`; and every existing test in
   `tests/test_tree_move.py`, `tests/work/test_move.py` and
   `tests/work/jira/test_jira_move.py` passes unchanged, among them
   `test_a_rename_onto_a_case_variant_names_the_folder_as_spelled` and
   `test_ac13_destinations_refused_as_usage_errors` (exit 2 for
   `--into resources` and stage folders stays).
7. Before the code change, each new test of criteria 1 to 4 fails (on macOS:
   1, 2a to 2c, 3 and 4 because the command exits 0; 2d because the message
   names `docs/taxonomy/Invoice/refund`).

## Risks

- **A move that works today is refused.** Anyone who relied on `--into`
  matching a folder in other case on macOS now gets exit 3. That is the
  intended change: the identifier they got was wrong. The message says the
  exact spelling to use.
- **A part matching an unrelated entry.** A part whose only match in other
  case is something that is not a folder the user meant (a file, or a folder
  made by hand) is now refused rather than made beside it. On a disk that
  ignores case that new folder could not have been made anyway; on one that
  respects case it would have broken Design 5.4 (c).
- **Message wording is matched by nobody yet**: new text, so no script can
  depend on it.

## Notes

- **Follow-up for the creators** (to be filed by the session that commits
  this item; this item does not file it): `tcw capabilities add auth/login`
  with `Auth` on disk writes into `Auth/login` on macOS and then crashes with
  a traceback at `tcw/capabilities/cli.py:113`; on a disk that respects case
  it, and `tcw capabilities add AUTH`, make folders differing only in case
  from `Auth` (`FsCapabilitiesStore.add` checks only `d.exists()`,
  `tcw/store/fs.py:3162`). `tcw taxonomy add` makes lower-case slugs, so it
  meets this only when a folder was given capitals by a rename or move; the
  web app's `POST /api/capabilities` and `POST /api/taxonomy` share the store
  code. Fix shape: the same `exact_child`/`exact_path` test on every part of
  the new path, refused with exit 3.
- **Simulating a disk that respects case is not needed.** The decision reads
  only `os.listdir`, which returns the same names on both kinds of disk, and
  CI already runs the suite on Linux. TCW's tests that do depend on the disk
  probe it and skip (`_case_insensitive` in
  `tests/test_override_letter_case.py:15-19`, `case_insensitive` in
  `tests/test_project_graph_paths.py`); these new tests must not, so that each
  runs on both kinds. A case-respecting disk image on macOS (`hdiutil`) was
  considered and rejected: it needs privileges a test run does not have.
- **Checked at spec time.** The Design's change and the plan's tests were
  applied to a scratch copy of the repository at `e47ec0e0`, on macOS. The 10
  new tests failed without the change, each for the reason criterion 7 gives,
  and passed with it; every test file that runs a move, with the object-folder
  tests, passed with it (547 tests). The full suite was not run at spec time.
