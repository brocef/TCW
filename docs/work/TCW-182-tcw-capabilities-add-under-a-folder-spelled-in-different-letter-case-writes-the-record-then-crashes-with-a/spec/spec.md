# Spec — tcw capabilities add under a folder spelled in different letter case writes the record, then crashes with a traceback

## Capability changes

Changed (declared in `capabilities.yaml`; nothing new or removed):

- `tcw.capabilities/capabilities/add-a-capability` — a path one of whose
  folders exists spelled in other letter case is refused with exit 3, naming
  the folder as it is spelled, and writing nothing.
- `tcw.capabilities/taxonomy/add-a-term` — the same for a term's folder.

No taxonomy term changes.

## Reproduction

Run on 2026-12-15 with the checkout at `90ce0fb3` (`tcw 4.3.0`, which imports
from this checkout), on macOS, whose disk ignores letter case, in a scratch
project made with `git init` and `tcw project new --id demo`, nothing piped on
standard input:

```
$ tcw capabilities add Auth --status Supported
wrote docs/capabilities/Auth/tcw-capability.yaml
wrote docs/capabilities/Auth/description.md
demo.capabilities/Auth
$ tcw capabilities add auth/login --status Supported
wrote docs/capabilities/auth/login/tcw-capability.yaml     (written into Auth/login on this disk)
...
  File "/Users/brian/Projects/TCW/tcw/capabilities/cli.py", line 113, in _warn_folder
    if cap.origin == "local" and (warning := st.folder_disagreement(cap)):
       ^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'origin'
exit 1
$ find docs/capabilities -type d
docs/capabilities
docs/capabilities/Auth
docs/capabilities/Auth/login
```

The same crash, with a folder that is not a capability (an organising folder):

```
$ mkdir docs/capabilities/Billing
$ tcw capabilities add billing/pay --status Supported
wrote docs/capabilities/billing/pay/tcw-capability.yaml
... AttributeError: 'NoneType' object has no attribute 'origin'
exit 1
```

The last part of the path in other case is refused on this disk, but the
message names the spelling typed, not the one on disk:

```
$ tcw capabilities add AUTH --status Supported
tcw capabilities add: capability already exists: AUTH
exit 3
$ tcw capabilities add Login --parent Auth --status Supported
tcw capabilities add: capability already exists: Auth/Login
exit 3
```

Taxonomy, with a folder made by hand with a capital letter:

```
$ mkdir docs/taxonomy/Refunds
$ tcw taxonomy add refunds
tcw taxonomy add: term already exists: refunds
exit 3
```

On a disk that respects letter case (typical on Linux), none of these finds
the existing folder: each command makes a second folder beside it, differing
only in case (`auth` beside `Auth`, `AUTH` beside `Auth`, `refunds` beside
`Refunds`). This was not run on Linux at spec time; it follows from the code
below, which asks the disk whether the exact path exists.

Expected, on both kinds of disk: each command is refused with exit 3, names
the folder as it is spelled on disk, and writes nothing.

## Problem

- `FsCapabilitiesStore.add` decides whether the new folder is free with
  `d.exists() or d.is_symlink()` (`tcw/store/fs.py:3243`), where `d` is the
  store's root joined with the path as typed (`:3240`). That asks the disk.
  A disk that ignores case answers "exists" for `AUTH` when `Auth` is there,
  and "does not exist" for `auth/login` when `Auth` holds no `login`; so
  `_write_entry` (`:3276`) makes `login` inside `Auth`. A disk that respects
  case answers "does not exist" for all of them, and `_write_entry` makes a
  case-variant folder.
- `add` then returns `self.get_local(path)` (`:3277`), which reads the path as
  typed and compares spelling exactly (TCW-110 Design 1.1), so it finds no
  capability at `auth/login` and returns None. `_add` passes that None to
  `_warn_folder` (`tcw/capabilities/cli.py:105`), which reads `cap.origin`
  (`:113`): the traceback. The record stays on disk, under an identifier that
  names nothing.
- `FsTaxonomyStore.add` has the same test, `d.exists() or d.is_symlink()`
  (`tcw/store/fs.py:2625`). It makes lower-case slugs (`:2582-2587`, a
  `--slug` with capitals is refused), and the folder of a `--parent` is the
  parent term's own spelling, so it meets this only beside a folder that has
  capitals for another reason (made by hand, or by a rename or move). A
  `--parent` spelled in other case is already refused cleanly as not found
  (`no such term: 'PAYMENTS' (the folder is spelled payments)`, exit 4,
  reproduced 2026-12-15).
- The rule being broken is TCW-114 Design 5.4 (c): no entry of the folder a
  new folder goes into may have its name, compared ignoring letter case, so
  that a disk that ignores case cannot merge two folders. TCW-118 applies it
  to a rename (`_check_free`, `tcw/move.py:288-299`), and TCW-180 to each part
  of a move's destination (`_moved_to`, `tcw/move.py:220-250`). Both decide by
  reading the folder's listing with `exact_child` (`tcw/object_folders.py:124-137`),
  never by asking the disk, so the two kinds of disk give the same answer.
  `add`, on both stores, has no such check.
- The web app's create routes call the same two `add` methods
  (`create_capability`, `tcw/serve/records.py:303-319`; the term route at
  `:219`), so they write the same way.
- **Sweep.** Every place the two record stores make a new object's folder:
  `_write_entry` and `_write_meta` (`tcw/store/fs.py:2206-2219`,
  `:2272-2287`), called from taxonomy `add` (`:2651`) and its override branch
  (`:2707`), taxonomy `set` (`:3062`), capabilities `add` (`:3276`) and
  capabilities `set`/`update_capability` (`:3913`). The two `add`s are the
  only ones that make a folder at a path the user typed; the `set` writes go
  to `_write_target` (`:2148`), at the id-path of an object that already
  exists, own or inherited. Work items: `FsBackend.create` makes the folder
  `<date>-<words>` (`tcw/work/fs_backend.py:345-353`), with `words` made by
  TCW from the title (lower case, reproduced: `tcw work new "a thing"` made
  `2026-12-15-a-thing`) inside the parent item's own folder, so it can only
  meet a case variant made by hand; checked with `path.exists()` (`:349`) and
  refused if found.

## Goals

1. `tcw capabilities add` (and `POST /api/capabilities`) refuses, with exit 3
   (HTTP 409 on the web route), a path in which any folder exists spelled in
   other letter case, naming that folder as it is spelled on disk, and writes
   nothing.
2. `tcw taxonomy add` (and `POST /api/taxonomy`) refuses the same way.
3. The two kinds of disk give the same answer, because the decision reads the
   folder listing as the move and rename checks do.
4. The words match the existing refusals for a move's destination, from one
   shared piece of code, so a move and an add cannot drift apart.
5. No traceback in any of the reproduced cases.

## Non-goals

- `tcw work new`: its folder name is made by TCW in lower case inside the
  parent item's own folder (Problem, Sweep), and the Jira backend's folder is
  named from the ticket key. Only a folder made by hand could differ in case,
  and that is refused as already existing on a disk that ignores case.
  Unchanged.
- `tcw capabilities set` and `tcw taxonomy set` writing a new override at an
  inherited path, where this project already has an organising folder
  spelled in other case: they write at the inherited object's id-path, not a
  typed one. Not reproduced; recorded in Notes as a candidate for its own
  item, not fixed here.
- Records already written under a mismatched folder by today's behavior,
  and pairs of folders already on disk whose names differ only in case:
  not cleaned up, and not reported (see Risks).
- Moves and renames: done by TCW-180 and TCW-118. The move code is only
  reorganised (Design 2), with no change to what it does or says.
- `_warn_folder` (`tcw/capabilities/cli.py:110-114`): once `add` cannot write
  to a path it then fails to read back, it is never given None. Not changed.

## Design

1. **One check of a path's spelling, per part.** A function in
   `tcw/object_folders.py`, next to `exact_child` and `exact_path`, holds the
   per-part decision now inside `_moved_to`'s walk (`tcw/move.py:226-250`).
   Given the folder a part is looked for in, the part, and the text to name
   in the message, it:
   - refuses (exit 3) when an entry's name differs from the part only in
     letter case and is a folder: `'<part>' in <given> is spelled <Found>
     here (<folder shown>); letter case counts in an id-path, so give it as
     <Found>`;
   - refuses (exit 3) when that entry is a file: `'<part>' in <given> differs
     only in letter case from the file <Found> here (<shown>); a folder cannot
     be made beside an entry whose name differs from it only in letter case`;
   - refuses (exit 3) when an entry of exactly that name is a file:
     `'<part>' in <given> is a file here (<shown>); a folder cannot be made
     where a file is`;
   - otherwise says whether a folder of exactly that name is there.
   These are today's three messages word for word. `_moved_to` calls it in
   place of its own lines, so a move's behavior and output are unchanged.

2. **`add` checks every part before anything is written.** In
   `FsCapabilitiesStore.add` and `FsTaxonomyStore.add`, after the checks that
   the path is legal and inside the store (`tcw/store/fs.py:3234-3242`,
   `:2613-2624`) and before the "already exists" test (`:3243`, `:2625`), walk
   the path from the store's root. The walk comes after the step that places
   the path inside its `--parent`'s folder (in capabilities `add`, `holder`
   and `_inside`, `tcw/store/fs.py:3230-3231`; in taxonomy `add`, the
   building of `full`, `:2611`), so the path checked is the whole path that
   would be written, including the parent's folders, not only the part the
   user typed:
   - every part but the last goes through the function of step 1, with the
     whole path as typed as the text to name;
   - the last part is looked up with `exact_child`. An entry spelled exactly
     the same falls through to the existing test, which refuses with today's
     `capability already exists: <path>` (or `term already exists: <path>`).
     An entry differing only in case is refused, exit 3:
     `'<last>' in <path> differs only in letter case from <Found> here
     (<shown>), which already exists; letter case counts in an id-path, and a
     folder cannot be made beside one whose name differs from it only in
     letter case`.
   Since the walk compares each part with the listing, the folder `add`
   writes is always spelled exactly as the identifier it prints, and
   `get_local` reads it back.

   A part missing from its folder ends the walk: nothing below it exists to
   compare with.

3. **The web app** needs no change of its own. Both create routes call these
   `add` methods, and the server already answers `Refused` with HTTP 409 and
   the message (`tcw/serve/server.py:83-87`).

4. **Order.** The new refusals come after the usage errors that were already
   there (a path that breaks the naming rules, a reserved name, too long, an
   invalid status or kind: exit 2) and before "already exists" and the
   inherited-path refusal, which they generalise. A file exactly at a middle
   part, today an `[Errno 20] Not a directory` error with exit 1 after the
   first `mkdir` fails (reproduced: `add notes/x` with a file `notes`), is
   now refused with exit 3 by the same walk, before anything is written.

## Abstraction litmus test

No new operation. `add` on the taxonomy and capabilities stores is an
existing operation; it gains a refusal. These are repository records, not
backend-owned facts (the litmus test's second question), and the check is a
private detail of the filesystem store: it reads the folder listing, as the
move and rename checks already do. A store that kept records elsewhere would
need its own answer to "is this name free", which it already needs for
"already exists". The function moved out of `tcw/move.py` is shared code
within the filesystem layer, not a model operation. The work backend is not
touched.

## Use cases

Dimensions touched: which disk a checkout is on, and the words a person or
agent reads.

- **UC-1, UC-3, UC-4** (a project's own taxonomy and capabilities in one
  repository, a monorepo, or a store in another repository): a mistyped case
  is refused as described. The listing is of the active project's own store
  folder, wherever it lives.
- **S-4** (copies of a checkout on other machines, CI): the case this hurts
  most. Today a macOS clone writes into the existing folder and crashes,
  while a Linux clone makes a second folder that, once committed, cannot be
  checked out cleanly on macOS. After the change both refuse with the same
  message, because the decision reads the listing, not the disk. The tests
  run on both: macOS locally, Linux in CI.
- **UC-2, UC-7** (inherited records): unchanged. An inherited object has no
  folder in this store, so the listing never holds it; `add` at an inherited
  path is refused as today (`tcw/store/fs.py:3247-3252`).
- **UC-6** (a related project not on this machine): unchanged; the check reads
  no other project.
- **UC-5, S-3** (work kept in Jira): not affected; work items are out of
  scope and no ticket is touched.
- **S-2** (harness): the CLI prints the message, so Claude Code, Codex and Pi
  see the same words.
- **S-8** (half-finished): the refusal comes before any write, so nothing is
  left to finish. Today's crash leaves a record behind; after the change it
  cannot.
- **S-9** (versions): no file format or key changes.
- UC-8, S-1, S-5, S-6, S-7, S-10, S-11: not affected; nothing here reads
  configuration, people, other families or version control.

Checklist: it looks only in the active project's own store (1); writes only
the active project's own new object (2); reads no other project (3); passes the
litmus test and does not touch the work backend (4); assumes no person (5);
needs no harness feature (6); stops before writing (7); costs a single project
one directory listing per part of the new path (8); changes no format (9); is
tested on the disks it claims, by running the same tests on macOS and in Linux
CI (10). No new setup was found, so `docs/development/use-cases.md` is not
changed.

## Acceptance criteria

In a project made with `tcw project new --id demo`, nothing piped on standard
input. "Writes nothing" means the listing of the store folder, taken
recursively, is the same before and after. Every criterion must hold on a
disk that ignores case and on one that respects it; the tests make no
assumption about the disk and do not skip on either.

1. With `Auth` made by `tcw capabilities add Auth`,
   `tcw capabilities add auth/login` exits 3, prints nothing on standard
   output and no `Traceback`, its standard error contains `'auth' in
   auth/login is spelled Auth here` and `give it as Auth`, and it writes
   nothing.
2. With `Auth` as in 1, `tcw capabilities add AUTH` exits 3, its message
   contains `'AUTH'`, `Auth` and `differs only in letter case`, and it writes
   nothing.
3. With `Auth/login` made by `tcw capabilities add Auth/login`,
   `tcw capabilities add Login --parent Auth` exits 3, its message contains
   `'Login'` and `login`, and it writes nothing.
4. With an empty folder `docs/capabilities/Billing` made by hand,
   `tcw capabilities add billing/pay` exits 3 with `'billing' in billing/pay
   is spelled Billing here`, and writes nothing.
5. With a file `docs/capabilities/notes`, `tcw capabilities add notes/x` exits
   3 with `'notes' in notes/x is a file here`, and writes nothing.
6. `tcw capabilities add Auth/login` (spelled as on disk) exits 0, prints
   `demo.capabilities/Auth/login`, and `tcw capabilities show Auth/login`
   finds it. `tcw capabilities add Auth` a second time still exits 3 with
   `capability already exists: Auth`.
7. With a folder `docs/taxonomy/Refunds` made by hand, `tcw taxonomy add
   refunds` exits 3, its message contains `'refunds'`, `Refunds` and
   `differs only in letter case`, and it writes nothing.
8. `POST /api/capabilities` with `{"path": "auth/login"}`, `Auth` existing,
   answers 409 with `code` `refused` and the message of criterion 1, and
   writes nothing; `POST /api/taxonomy` in the case of criterion 7 answers
   409 likewise.
9. Every existing test of a move or rename passes unchanged, including the
   ones that assert TCW-180's three messages (`tests/test_tree_move.py` and
   the other move tests), so the shared function did not change a move.
10. No new test is skipped on either kind of disk: none of them probes the
    disk or carries a `skipif` about letter case.

## Risks

- **The move code is touched.** Moving TCW-180's lines into a shared function
  could change a move's messages or the order of its checks. Mitigated by
  moving the lines without rewording, keeping the call at the same place in
  the walk, and criterion 9.
- **A project that already has folders differing only in case.** One
  already holding `Auth` and `auth` side by side (made on a disk that
  respects case, such as Linux) keeps both usable: `exact_child`
  (`tcw/object_folders.py:134`) returns an exact-spelling match before it
  looks for one differing in case, so `add auth/x` and `add Auth/x` both
  pass the walk and write into the folder spelled as typed. Only a third
  spelling, such as `AUTH/x`, is refused. This change does not remove such
  pairs that already exist on disk, and does not warn about them; it only
  stops `add` from making new ones. Criterion 6 covers the exact spelling.
- **Cost.** One `os.listdir` per part of the new path. Paths are a few parts
  deep; the move check already does the same.

## Autonomous decisions

- Whether to share the per-part check with `tcw/move.py`, whether to include
  `tcw taxonomy add`, and whether to refuse with exit 3 / advisor 1 (a
  separate Opus agent) said: agreed with all three, and added two checks: say
  that the walk runs after the `--parent` placement step
  (`tcw/store/fs.py:3230-3231`), and confirm that `tcw/object_folders.py` can
  import `shown` and `Refused` without an import loop / advisor 2 (Codex)
  said: agreed with all three, and corrected the Risks paragraph about
  existing `Auth`/`auth` pairs, since an exactly spelled folder stays usable
  and the change does not remove pairs already on disk / chosen: share the
  check, include taxonomy, exit 3; both corrections applied (Design 2, Risks,
  plan step 1) / why: one function keeps a move's and an add's words from
  drifting, taxonomy `add` has the same flaw, and exit 3 is what the existing
  "already exists" and move refusals use.
- Naming the shared function `spelled_part` and placing it in
  `tcw/object_folders.py` beside `exact_child` / decided without consulting;
  not significant.
- Leaving `set` writing an override at an inherited path out of scope, as a
  follow-up candidate (Notes) / decided without consulting; not significant.
- Leaving `tcw work new` out of scope / decided without consulting; not
  significant.
- Not cleaning up records already written under a mismatched folder /
  decided without consulting; not significant.
- Leaving `_warn_folder` unchanged / decided without consulting; not
  significant.

## Notes

- Possible follow-up, not filed by this spec (the lead files items):
  `tcw capabilities set` and `tcw taxonomy set` on an inherited object write
  a new override folder at its id-path through `_write_target`
  (`tcw/store/fs.py:2148`). If this project already has an organising folder
  spelled in other case on that path, the same mismatch may arise. Not
  reproduced; it needs a parent project and was left out to keep this item
  to the paths a user types.
- The original request text cites `tcw/store/fs.py` "around line 3162" for
  the existence check; it is now at `:3243`.
- QA plan, to be posted on the ticket when the item is moved on (not posted
  by this spec's author, at the lead's instruction):

  ```
  QA plan

  Environment: a new, empty folder with `tcw` installed; run `git init`, then
  `tcw project new --id demo`. No accounts needed. Best run on both a Mac and
  a Linux machine (or rely on CI for Linux).

  1. Adding under a folder typed in other letter case is refused cleanly.
     Run `tcw capabilities add Auth --status Supported`, then
     `tcw capabilities add auth/login --status Supported`.
     Expected: no Python traceback; a one-line error saying 'auth' is spelled
     Auth here and to give it as Auth; exit status 3; no folder login inside
     docs/capabilities/Auth (and no folder docs/capabilities/auth on Linux).
  2. A whole name in other case is refused, naming the existing spelling.
     Run `tcw capabilities add AUTH`. Expected: an error saying it differs
     only in letter case from Auth; exit 3; nothing new on disk.
  3. Spelling it as on disk still works. Run
     `tcw capabilities add Auth/login --status Supported`. Expected: prints
     demo.capabilities/Auth/login; `tcw capabilities show Auth/login` shows it.
  4. The same rule for taxonomy. Run `mkdir docs/taxonomy/Refunds`, then
     `tcw taxonomy add refunds`. Expected: refused, naming Refunds; exit 3.
  5. The web app. Run `tcw serve`, and create a capability with path
     auth/other from the page. Expected: the page shows the same refusal and
     no capability is created.

  Not tested: work items (`tcw work new`), which name their own folders;
  moves and renames, already covered by TCW-180 and TCW-118.
  ```
