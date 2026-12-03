# Spec — Let a project keep taxonomy and capability state as front matter in description.md

## Capability changes

Declared in this item's `capabilities.yaml`; no record is written at spec.

- **New** `tcw.capabilities/cli/keep-a-records-fields-as-front-matter`: a
  project's `record-layout` setting, and what every command does with a
  term or capability under each value.
- **New** `tcw.capabilities/cli/convert-records-between-layouts`: the
  `tcw project convert-records` command.
- **Changed**, because each describes the two-file layout as the only one:
  `cli/read-a-file-by-the-format-version-it-records`,
  `cli/group-objects-in-organising-folders`, `cli/validate-a-project`,
  `capabilities/add-a-capability`, `capabilities/override-inherited`,
  `capabilities/remove-a-capability`, `capabilities/validate-capabilities`,
  `taxonomy/add-a-term`, `taxonomy/browse-the-term-forest`,
  `taxonomy/label-a-term`, `taxonomy/override-an-inherited-term`,
  `taxonomy/remove-a-local-term`, `taxonomy/validate-the-taxonomy`.
- **Taxonomy**: new `tcw.taxonomy/record-layout`; changed
  `tcw.taxonomy/state-file`, `object-folder`, `organising-folder`,
  `format-version`, `term`, `capability`.

The work records that mention `description.md`
(`work/adopt-a-jira-ticket`, `work/keep-work-items-in-jira`) are about work
items and are not changed.

## Problem

A term or capability is a folder holding two files that are always read and
written as a pair: a state file with its fields, and `description.md` with its
body (`fixed_files`, `tcw/object_folders.py:57-63`; `_write_entry`,
`tcw/store/fs.py:2196`). The state file's name is also what makes a folder an
object: `walk` classes a folder holding it as an object and every other folder
as organising (`tcw/object_folders.py:175`, classification at `:212-245`),
and `is_object` applies the same rule (`:268-279`).

A maintainer who wants one file per record, with its fields as YAML front
matter at the top of the Markdown, cannot have it. Nothing is broken today;
this is a requested choice.

Facts about the current code that the design has to respect:

1. **Removal guard.** `removal_blockers` (`tcw/object_folders.py:309-325`)
   refuses `rm`/`reset` of a folder holding child objects by searching for
   state-file names only. A child kept as front matter would not be found, and
   would be deleted with its parent.
2. **"No description" vs "empty description".** A `Declaration`'s
   description is text or `None` (`tcw/store/base.py:405-415`), and
   `missing_parts` calls an object with `None` incomplete
   (`base.py:462-470`), reported by `_incomplete` as "has no description.md"
   (`fs.py:2326-2337`). Combining over an inheritance chain already uses only a
   non-blank description (`base.py:543-548`), so `None` and `""` differ only
   for completeness, for the `Unused` decision (`base.py:505-508`), and in the
   web API's `declaredDescription` (`None` or the stripped text,
   `fs.py:3809`, sent by `serve/records.py:300`; the client folds both to
   `""`, `web/client/src/ui/app.tsx:845`). Writers
   keep the difference by writing the state file alone when no description is
   declared (`fs.py:2978-2983`, `:3825-3833`).
3. **Validate's YAML scan reads `*.yaml` only** (`tcw/validate.py:423-482`).
   A syntax error there sets `yaml_syntax_error`, which skips the component
   checks (`:606-608`) — the only thing that keeps a `yaml.YAMLError` from
   escaping `_run_check`, which does not catch it (`validate.py:328`).
4. **Offset-based rewrites, and the move guard.** A move rewrites the state
   file's own `id` (`rewrite_own_id`, `tcw/rewrite.py:289`) and references in
   fields (`rewrite_yaml`, `:232`) by character offsets into the state file's
   text. It is refused when `unreadable_records` (`rewrite.py:458-470`) reports
   anything (`move.py:302-305`); that function reads only
   `<folder>/<state file>`, and an absent file reads as `({}, None)`, so it
   reports nothing for it. `rewrite_references` then skips any record it
   cannot read with a bare `continue` (`rewrite.py:357-362`), and keys its
   planned writes by path, so a link rewrite of a `.md` file (`:364-374`)
   replaces any field rewrite planned for the same file. `move._own_id`
   (`move.py:489-495`) and `_folder_warning` (`:515-516`) build the state
   file's path directly.
5. **The front matter helper loses text.** `split_front_matter`
   (`tcw/work/layout.py:41-49`) splits on `splitlines()` and rejoins with
   `"\n"`, dropping `\r\n` and the final newline, and returns no offsets. It is
   fit for reading verdicts, not for rewriting a record in place.
6. **Version checks** go through `read_state` → `_versioned` →
   `version_problem(..., state=True)` (`tcw/object_folders.py:427-452`,
   `tcw/project_files.py:142-165`). `state_text` keeps an existing
   `tcw-version` line exactly as written (`object_folders.py:455-470`), found
   by `existing_version_line`, which scans every line of the file
   (`:455-466`).
6a. **Listing a broken state file.** `_listable` leaves a record out of a
   listing only for a version problem; a state file that does not parse
   "stays listed: the readers that parse it report it" (`fs.py:1447-1460`).
6b. **Symbolic-link guard.** `_entry_readable` refuses a record whose state
   file is a link out of the store, because an escaped state file reads as an
   empty mapping and becomes a phantom term (`fs.py:1424-1433`).
6c. **Label idempotency.** `set_labels` writes nothing when the stored labels
   already say what was asked, judged by `state.is_file()` (`fs.py:2582-2586`).
7. **Each store reads its own project's shared file.** `FsTreeStore` reads
   `.tcw/tcw-config.yaml` directly (`fs.py:1499-1520`); a parent's store is
   opened at the parent's root (`fs.py:1771-1789`, `tcw/locate.py:119-132`),
   so each member of an inheritance chain already sees its own project's
   settings.
8. **Unknown configuration keys at the top level, and under `taxonomy:` and
   `capabilities:`, are accepted silently** (`tcw/config_keys.py:11-13`;
   `docs/use-cases.md` S-9 known gaps). A TCW 4.2 would therefore ignore the
   new key and, finding no state files, list an empty store with exit 0.
9. **The web app** reaches records only through the stores
   (`tcw/serve/records.py:188-330`); the client does not know either file
   name (`web/client/src/model/types.ts:211-284`).
10. **Modified times and revision tokens** read both files
    (`_object_modified`, `fs.py:2173-2175`; `_capability_resources`,
    `fs.py:154-157`; `_entry_texts`, `fs.py:1624-1628`).
11. **`tcw migrate`** (3.x to 4) writes 4.0 state files
    (`tcw/migrate/stores.py:265-360`) and, for overrides, tests whether a
    parent's capability is gone by looking for `tcw-capability.yaml`
    (`tcw/migrate/overrides.py:112`, `:221`).

## Goals

- A project chooses, with one shared setting, whether its terms and
  capabilities keep their fields in a state file (today) or as front matter
  in `description.md`.
- Under either choice every command, the web app and `tcw validate` behave the
  same from the user's side, apart from which files hold the record.
- A project that sets nothing behaves exactly as today, byte for byte.
- One command converts a project's records from one layout to the other,
  safely when interrupted.
- No record is ever silently lost from a listing, and no child is ever
  deleted unguarded, whichever layout a folder is in.

## Non-goals

- Work items. `tcw-work-item.yaml` and an item's `capabilities.yaml` stay as
  they are.
- A different layout per namespace (the requester chose one setting).
- `tcw project new --record-layout`. A new project chooses with
  `tcw project convert-records --to front-matter`, which on an empty project
  only writes the setting.
- Changing `tcw migrate` (3.x to 4) to write front matter. It writes the
  state-file layout, as today; a project converts afterwards. Only its readers
  of a *related 4.x project's* records change (Design 7).
- Converting TCW's own `docs/taxonomy` and `docs/capabilities`.
- Fixing S-9's known gap for unknown keys in general; Design 6 closes it only
  for this key.
- Front matter closed by `...`, TOML front matter (`+++`), or any other
  delimiter.

## Design

### 1. The setting

1.1. A top-level key in `.tcw/tcw-config.yaml`:

```yaml
record-layout: front-matter   # or: state-file (the default)
```

Values are `state-file` and `front-matter`. Absent means `state-file`. Any
other value is a configuration error naming the key and both values, from
every command that opens a taxonomy or capabilities store and from
`tcw validate`.

1.2. It is **shared only**. Not in `PERSONAL_KEYS` (`tcw/config.py:50-57`), so
the personal and user-wide files refuse it as they refuse every shared key
(`config.py:610-640`); in `config_keys.known_keys` as `parents` is, so an
override variable for it is refused as one for a shared key (corrected at qa:
left out of the table, the key was reported as not existing); not in `INHERITED_KEYS` (`config.py:69`), so a parent's value
never reaches a child. It describes the project's own files, which every
person must read the same way.

1.3. `tcw project config` shows it like any other key, with its source.

### 2. The front-matter record

2.1. Under `front-matter`, a term or capability is a folder holding
`description.md` whose text is:

```
---
tcw-version: 4.3.0
name: Feature
relatesTo:
    - tcw.taxonomy/vocabulary
---

The body, exactly as the description was given.
```

2.2. **Reading.** A leading UTF-8 byte-order mark is ignored. The first line
must be exactly `---`. The front matter ends at the next line that is exactly
`---`. On both delimiter lines a trailing `\r` is allowed, so a file saved
with Windows line endings reads the same. The
YAML between them is the state mapping, read by the same rules as a state
file (Design 2.4). After the closing line, one line ending (`\n` or `\r\n`),
if present, is the separator; everything after it is the body. A body of
nothing (or only the separator) is the empty description.

2.3. **Writing.** `---\n`, the state text exactly as `state_text` would write
it to a state file (`object_folders.py:468`, so an existing `tcw-version` line
is kept as written), `---\n`, then `\n` and the body when the body is not
empty. The existing version line is looked up in the front matter's text
only, never in the body (Problem 6). A byte-order mark present in the file
being rewritten is kept; TCW never adds one. Reading what was written gives back the same mapping and the same body,
byte for byte, `\r\n` included (AC 3).

2.4. **Versions.** The front matter's mapping goes through `version_problem
(..., state=True)` exactly as a state file does (`project_files.py:142`). A
newer, missing or malformed `tcw-version` gives the same message, naming
`description.md`. A front-matter record created by this TCW gets
`version_line()`; an existing record's version line is never changed by an
edit (as today) nor by conversion (Design 5.4).

2.5. **One parser, with offsets.** A new function returns, for a file's text,
the front matter's text, its start and end offsets in the file, and the body's
start offset, or says there is no front matter. Readers, writers,
`rewrite_own_id` and `rewrite_yaml` all use it; rewrites edit only inside the
front matter span, shifted by its start (Problem 4). `split_front_matter`
stays as it is for verdict rounds.

2.6. **Description is always declared.** A front-matter record always has
`description.md`, so its declared description is its body, possibly empty;
it is never `None`. Consequences, each intended:
  - Combining is unchanged: an empty body falls through to the next chain
    member's description (`base.py:543-548`), as an override with no
    `description.md` does today.
  - An orphaned override (overriding nothing) is no longer reported as lacking
    a description; it is still reported for a missing `name` or `Status`.
  - Writers never need "state alone": every write is the one file, and an
    edit of fields alone keeps the body byte for byte.
  - The web API sends `declaredDescription: ""` where the state-file layout
    sends `null` for an override with no `description.md`. The client shows
    both the same (Problem 2). Accepted.
  - In `combine`'s `Unused` decision (`base.py:505-508`), a front-matter
    member always counts as complete on its description, so in a family whose
    projects use different layouts, whether a two-parent clash is reported as
    undecided can depend on a member's layout. Accepted: it changes a warning,
    never which record wins or what it shows.

### 3. Which folders are records

3.1. **The marker follows the setting.** `walk`, `is_object`,
`objects_below`, `folder_parent` and every other test for "is this folder an
object" take the store's layout. Under `state-file` the marker is the state
file (today). Under `front-matter` it is `description.md`. A folder holding the
marker is an object folder; the rest of TCW-111's classification (fixed
files, `resources/`, organising, misplaced, rows a–h and n) is unchanged, with
the fixed files under `front-matter` being `description.md` alone. A
`description.md` directly in the store's root under `front-matter` is
reported as the state file in the root is today (TCW-111 row for a state file
at the root: the root is not an object).

Under `state-file`, recognising 3.2's other-layout record means `walk` and
`is_object` read the first lines of a `description.md` in a folder that holds
no state file; today they only test which files exist. Both read it the same
way, so they always agree.

3.2. **A record in the other layout is never silent.** Each layout recognises
the other's record and reports it rather than misreading it:
  - Under `front-matter`, a folder holding `tcw-taxonomy.yaml` /
    `tcw-capability.yaml` is a record in the other layout.
  - Under `state-file`, a folder with no state file whose `description.md`
    has front matter holding a `tcw-version` key is a record in the other
    layout.
  - Under either layout, a folder holding a state file **and** a
    `description.md` whose front matter holds a `tcw-version` key is half
    converted (Design 5.5), with the message
    `<folder>: this record is half converted between layouts; run 'tcw project convert-records'`.
  Such a folder is treated as an object whose state cannot be read: it is
  left out of `list` with a line on standard error and exit 1, `show`/`set` of
  it exit 1, `rm` of it removes it, as `rm` removes a record whose version
  cannot be read (corrected before release: this said `rm` exits 1), a move or rename anywhere in the project is refused
  (Design 4.6), `tcw validate` reports an error at the file, and every object
  inside it is still listed (the same path as a state file with a version
  problem, `fs.py:1448-1468`, `tcw/output.py:53`). The message is:
  `<file>: this record is in the <other> layout, but the project's record-layout is <this>; run 'tcw project convert-records'`.

3.3. **A front-matter folder with problems** (under `front-matter`), each
handled as the matching state-file problem is today:
  - `description.md` with no front matter (first line not `---`, or no
    closing `---`): treated as a missing `tcw-version`, a version problem —
    left out of `list` (Problem 6a), with "has no front matter: its first line
    must be `---`, followed by '<version line>'". When the first line is
    `---` and only the closing line is missing, the message says that instead
    (corrected at qa: the first wording asked for a line that was there).
  - Front matter that does not parse, has a duplicate key, or is not a
    mapping: as a state file that does not parse — it stays listed, the
    readers that parse it report it, and `tcw validate` reports it (Design
    8.1), with the YAML error's message and the line number within
    `description.md` (counting the opening `---` as line 1).

3.4. **Removal guard, layout-independent.** `removal_blockers` counts as a
child object, below the folder being removed, any state file (today) **and**
any `description.md` whose front matter holds a `tcw-version` key, whatever
the project's layout. Under `front-matter` it also counts every
`description.md` outside a `resources/` folder, whatever its front matter
holds, because each makes its folder a record: a child whose front matter is
missing, broken or without `tcw-version` is a record with a problem, and must
guard its parent as a child state file without `tcw-version` does. (Corrected
at review round 1, F1: the first wording let `rm` delete such a child.)
Over-refusing a stray file is acceptable; deleting a record is not.

### 4. Every reader and writer

4.1. The store asks its own layout (from its own project's shared file,
Problem 7) for every read and write. Code that reads or writes a member of an
inheritance chain asks that member's store, never the active store, so a child
under `state-file` inheriting from a parent under `front-matter` (or the other
way) reads each correctly.

4.2. Under `front-matter`, every writer (`add`, `_add_override`,
`set_labels`, `update_term`, capabilities `add`/`set`/`update_capability`,
`rewrite_own_id`, `rewrite_references`) writes `description.md` alone,
atomically, through `_write_files`/`_atomic_write_all`, with its rollback
(`fs.py:937`, `:1540`). No command creates a state file in a front-matter
project.

4.2a. Every function that builds a state file's path, names it in a message,
or tests for it takes the layout from its store: `_entry_readable`, which
then guards `description.md` against a link out of the store (Problem 6b);
`set_labels`' "nothing changed" test, which then tests the marker
(Problem 6c); `_View.unreadable_problem` (`fs.py:2268`); the check locations
at `fs.py:2798`, `:2843`, `:3590`, `:3641`; `shape_problems`' misplaced and
unmade messages and `length_problems` (`object_folders.py:342`, `:375-378`,
`:401-407`); `validate._resource_folders` (`validate.py:416`); and
`move._own_id` and `_folder_warning` (Problem 4). Each takes the layout as a
parameter whose default is `state-file`, so callers and tests that pass
nothing behave as today.

4.3. Modified time and the revision token use `description.md` (and, for a
capability, its listed `prependedDocs`/`appendedDocs`) under `front-matter`
(Problem 10).

4.4. `prependedDocs`, `appendedDocs` and term `attachments` are unchanged:
fields in the front matter, files in `resources/`.

4.5. `rewrite_links` and validate's `tcw://` link check read the body only
under `front-matter`; field references are rewritten through the front matter
span (Design 2.5). When one `description.md` needs both a field rewrite and a
link rewrite, they are applied in turn to the same text and written once, so
neither replaces the other (Problem 4).

4.6. **Moves are guarded in both layouts.** `unreadable_records` and
`_records` (`rewrite.py:96`, `:458`) read each record through the store's
layout, and `unreadable_records` reports every record 3.2 and 3.3 call
unreadable (other layout, half converted, no front matter, front matter that
does not parse), so `_check_records` refuses the move before anything is
written. `field_problems` (`rewrite.py:425`) parses the front matter, not the
whole `description.md`.

### 5. `tcw project convert-records`

5.1. `tcw project convert-records [--to state-file|front-matter] [--dry-run]`.
With `--to`, it converts to that layout and then writes `record-layout` to the
shared file. Without `--to`, it converts to the layout the shared file already
names (for someone who edited the setting by hand, or to finish an
interrupted run).

5.2. **Scope.** The active project's own taxonomy and capabilities stores
only. Parents, children and other projects are never touched (TCW-114); each
converts itself. A store in another repository (UC-4) is converted, and every
file is named.

5.3. **Before writing anything** it reads every record of both stores and
refuses, exit 1, listing each problem, if any record is unreadable for any
reason other than being in the source layout (version problem, YAML error,
missing front matter), or if a folder holds both layouts with different
mappings (5.5). It also refuses if `--to` names a layout and the shared file
cannot be edited, and, listing each one:
  - converting to `front-matter`: an organising folder, or the store's root,
    holding a `description.md`, since under `front-matter` that file would
    make the folder an object and change the parent of every object inside it
    (Design 3.1);
  - converting to `front-matter`: a state file containing a line that is
    exactly `---` or `...` (a YAML document marker), which would end the
    front matter early;
  - a record to convert whose state file or `description.md` is a symbolic
    link, or is spelled in other letter case (added before release).
  Each record's files, and the shared file, are read again just before they
  are written; one that changed since stops the run as a failed write does
  (5.5), so an edit made meanwhile is never replaced (added before release).

5.4. **Per record**, the state text moves verbatim: the YAML text of the state
file becomes the front matter (or the reverse), comments, quoting, key order
and the `tcw-version` line kept exactly. A state file with no final newline
gains one when it becomes front matter, so the closing `---` stays on its own
line; converting back keeps that newline. To front matter: write
`description.md` with the front matter and the existing body (empty when there
was no `description.md`), then delete the state file. To state file: write the
state file, then rewrite `description.md` to the body alone. An empty body
becomes an empty `description.md` (a declared empty description, Design 2.6).

5.5. **Interrupted runs.** A folder holding both a state file and a
`description.md` with front matter is half converted (and reported by every
command, Design 3.2). If the two parsed mappings are equal, a run finishes it:
the target layout's text is kept as it is, and the other's part is removed
(the state file, or the front matter, leaving the body).
If they differ, it is refused (5.3) naming both files, since someone edited
one of them.

5.6. **The setting last.** `record-layout` is written only after every record
is converted. When the result is `front-matter` and the shared file's
`tcw-version` is older than the first version that supports the key, it is set
to the running TCW's version in the same write (Design 6), including on a run
that finds no record to convert. Converting to `state-file` never changes the
version, so teammates on an older TCW can read the project again. On a failure part-way, the setting is
unchanged, every converted record is in the target layout, and the message
says to run the same command again.

5.7. **Output.** Nothing on standard output. On standard error, each file as
`wrote <path>` or `removed <path>`, then one line
`converted <n> records to <layout>`; `--dry-run` prints the same lines prefixed
`would ` and writes nothing. Nothing to convert: `nothing to convert; records
are already <layout>`, exit 0. It never stages or commits (S-11).

### 6. Older TCW versions

6.1. Writing `record-layout: front-matter` through 5.6 stamps the shared
file's `tcw-version` with the running version (4.3.0 or later). This is a
migration in the sense of `tcw.taxonomy/format-version` ("changed only by a
migration"), and that term's text names `tcw project convert-records` as one.
Records keep their own version lines (a front-matter record may say 4.0.0);
that is safe because no TCW older than this change reads `description.md` as
a record. A TCW 4.2 then
refuses the project as written by a newer TCW, saying to upgrade
(`project_files.py:162-164`), instead of listing empty stores.

6.2. `tcw validate` reports an error when `record-layout` is `front-matter`
and the shared file's `tcw-version` is older than the first version that
supports it, saying to run `tcw project convert-records`, which sets both. This
catches a hand-edited setting before an older TCW misreads the project.

### 7. Other readers

`tcw migrate`'s readers of a related 4.x project's records
(`tcw/migrate/overrides.py:112`, `:221`, and `ancestor_paths`' walk at `:264`,
which feeds the D2 reports at `:277`) and `tcw/migrate/plan.py:103` go
through the layout-aware tests of Design 3, using that project's own setting.
Its writers keep writing the state-file layout for the project being migrated.

### 8. Validate

8.1. Under `front-matter`, validate's YAML scan (Problem 3) also parses the
front matter of every object folder's `description.md` with
`_UniqueKeyLoader`, reporting syntax errors, duplicate keys and non-mappings
at `description.md` with Design 3.3's line numbers, and setting
`yaml_syntax_error` exactly as a state file does (a syntax error or a
non-mapping sets it, so the component checks are skipped rather than raising;
a duplicate key does not, `validate.py:466-468`, so the component checks still
run and may report the same file again).

8.2. It reports records in the other layout (3.2), half-converted folders
(5.5), and the stale version of 6.2.

### 9. Documentation

Guides `docs/guide/taxonomy-and-capabilities.md` and
`docs/guide/linking-and-validation.md`, `docs/lifecycle/abstraction.md:100-103`,
the `capabilities`, `taxonomy` and `setup` skills' descriptions of the folder,
and `skills/configure/references/stores.md` and `personal.md` for the key.
The 3.x→4.0 migration guide is historical and is not changed.

## Abstraction litmus test

- **The `record-layout` setting and the front-matter file format**:
  filesystem-adapter private detail. Taxonomy and capabilities are owned by
  the repository, not by a work backend; the backend interface
  (`tcw/work/backend.py`) is untouched. A non-filesystem store would have no
  use for the setting, and the model's vocabulary (term, capability, fields,
  description) does not change.
- **`tcw project convert-records`**: a filesystem-store operation, like
  `tcw project provision`. It rewrites files; nothing in the model calls it.
- No new model or backend operation.

## Use cases

- **UC-1 single project**: nothing changes unless it opts in; no new output,
  file or cost (AC 1).
- **UC-2 library others read / UC-7 public library**: a reader may use a
  different layout from the library; each reads the library's records by the
  library's setting (Design 4.1, AC 9).
- **UC-3 monorepo**: each project has its own setting; inheritance across
  differing layouts works (AC 9).
- **UC-4 planning workspace, stores in other repositories**: the store's
  layout comes from the owning project's shared file wherever the store sits;
  convert names every file it writes (5.2).
- **UC-5 shared Jira project**: not affected; taxonomy and capabilities are
  files in both work backends.
- **UC-6 related project not on this machine**: unchanged; an unavailable
  parent is reported as today, whatever its layout.
- **UC-8 several families**: no change.
- **S-1 / S-6**: the convert command asks nothing and runs unattended.
- **S-2 harness**: CLI only; skills describe both layouts.
- **S-3 backend**: same in files and Jira modes.
- **S-4 worktrees and clones**: the setting is in a tracked file, so every
  copy agrees once it has the commit.
- **S-5 personal configuration**: refused in personal and user-wide files and
  by environment variables (1.2, AC 2).
- **S-7 several people**: one person converts and commits; others reading
  the pulled tree get consistent files and the version stamp of 6.1.
- **S-8 partial failure**: Design 5.5-5.6; a rerun finishes (AC 13).
- **S-9 older and newer TCW**: Design 6 (AC 14, AC 15). New code still reads
  every file an older version wrote: a project with no setting is unchanged.
- **S-10 files TCW does not own**: only folders inside the stores are
  classified. Under `state-file`, a stray `description.md` with front matter
  in an organising folder is reported, never deleted (3.2, 3.4); a converting
  run refuses while any organising folder holds a `description.md` (5.3).
- **S-11 version control**: the command never stages or commits.

Checklist: 1 — 4.1/5.2; 2 — 5.2; 3 — 4.1; 4 — litmus above; 5 — S-1/S-6;
6 — S-2; 7 — 5.5/5.6; 8 — UC-1; 9 — Design 6; 10 — AC 9 and AC 11 use two
projects in separate folders with the parent's stores in a third repository.

## Acceptance criteria

1. A project with no `record-layout` key: the existing test suite passes
   with no test changed (every layout parameter defaults to `state-file`,
   Design 4.2a), and `tcw taxonomy add`, `tcw capabilities add`, `set`, `move`
   and `rm` write the same files with the same bytes as before the change.
2. `record-layout` in `.tcw/tcw-config.local.yaml` or the user-wide file is
   refused with the existing shared-key message; `TCW_RECORD_LAYOUT__<ID>`
   sets nothing; a value other than the two makes `tcw taxonomy list`,
   `tcw capabilities list` and `tcw validate` each exit 1 with a message
   naming the key and both values.
3. Under `front-matter`, `tcw taxonomy add` and `tcw capabilities add` create
   a folder holding `description.md` only, laid out as Design 2.1/2.3;
   reading it back gives the same fields and body. A body containing `\r\n`
   line endings, a leading blank line and no final newline survives an edit
   of a field byte for byte. A file saved entirely with `\r\n` endings, and
   one starting with a byte-order mark, read as records, and an edit keeps the
   byte-order mark.
4. Under `front-matter`, each of these gives the same standard output and
   exit code as under `state-file`, and the same standard error once file
   paths are replaced by the record's id-path: `show`, `list`, `set`,
   setting and clearing a label (clearing twice writes nothing the second
   time), override of an inherited object, `reset`, `rm`, and `move`/rename.
   The move fixture has a record whose front matter references the moved
   object **and** whose body holds a `tcw://` link to it, and both are
   rewritten. The fixture includes a capability with `prependedDocs`, whose
   composed body is the same. The web app's create and edit answers are the
   same JSON, with `declaredDescription` `null` and `""` counted equal.
5. Under `front-matter`: a `description.md` with no front matter or with
   unclosed front matter is left out of `list`, named on standard error with
   Design 3.3's message, exit 1. One with a YAML syntax error, a duplicate key,
   or front matter that is a list: `tcw validate` reports an error at that
   file, with the line number for the syntax error, and exits 1; no command
   prints a Python traceback.
6. Under `front-matter`, a record whose `tcw-version` is newer than the
   running TCW, missing, or not text gives `version_problem`'s message naming
   `description.md`.
7. Each case of Design 3.2 — other layout in both directions, and a
   half-converted folder under both layouts — is reported by `list` (stderr,
   exit 1) and `tcw validate` (error) with its message; an object inside it is
   still listed; `show` of a half-converted record exits 1 rather than
   printing the front matter as description.
8. `rm` and `reset` of a folder with a child kept as front matter refuse, in
   either layout of the project being edited.
9. Two projects in separate folders, the parent's taxonomy and capabilities
   stores in a third repository (UC-4): a child under `state-file` inheriting
   from a parent under `front-matter`, and the reverse, show combined fields
   and descriptions identical to both projects being under `state-file`.
10. An override under `front-matter` with an empty body shows the parent's
    description; an orphaned front-matter override with a `name` (and, for a
    capability, a `Status`) and an empty body is not reported incomplete.
11. `tcw project convert-records --to front-matter` on the project of AC 9
    whose stores sit in another repository, holding terms, capabilities,
    overrides, a record with no `description.md`, a state file with a comment,
    one with a hand-quoted `tcw-version`, and one with no final newline:
    afterwards no state file remains; every record shows as before; the
    comment and quoted version line are in the front matter as written;
    standard error names every file written and removed by its path in that
    repository; `record-layout: front-matter` and the running version are in
    the shared file; `tcw validate` passes. `--to state-file` then gives back
    the original files byte for byte except that the record with no
    `description.md` now has an empty one and the state file with no final
    newline now ends with one, and leaves the shared file's `tcw-version`
    unchanged.
12. `--dry-run` writes nothing and prints the `would` lines; a second real run
    prints `nothing to convert…` and exits 0.
13. A run stopped after some records (simulated by a failing write) leaves the
    setting unchanged; every command reports the half-converted folder
    (AC 7); running the same command again finishes. A half-converted folder
    whose two mappings differ is refused before any write, naming both files.
14. After `--to front-matter`, the shared file's `tcw-version` is the running
    version, so a TCW whose version is lower refuses the project (tested by
    patching `__version__`).
15. `record-layout: front-matter` set by hand with a `tcw-version` older than
    the supporting version: `tcw validate` errors, naming
    `tcw project convert-records`; running it without `--to` restamps the
    version and exits 0.
16. `tcw project convert-records` never changes a parent's or child's files
    (checked with a family of three projects).
17. `tcw project config` prints `record-layout` with its value and the source
    `project` when set, and the built-in `state-file` when not.
18. Under `front-matter`, a folder holding objects but no `description.md` is
    organising; a folder inside an object with no `description.md` is
    reported as misplaced naming `description.md`; a `description.md` in the
    store's root is reported as the root's state file is today.
19. `convert-records --to front-matter` refuses, writing nothing, when an
    organising folder or the store's root holds a `description.md`, when a
    state file holds a line that is exactly `---` or `...`, and when the
    shared file is read-only; each refusal names the file.
20. `tcw migrate` of a 3.x child whose parent is a 4.x project under
    `front-matter` reports the same D2 and override findings as when the
    parent is under `state-file` (`tests/migrate/test_migrate_overrides.py`).

### Coverage

| Design rule | Criteria |
| --- | --- |
| 1.1 setting, values, errors | 1, 2 |
| 1.2 shared only | 2 |
| 1.3 `project config` | 17 |
| 2.2-2.3 read/write format, line endings, BOM | 3 |
| 2.4 versions | 6, 14 |
| 2.5 parser with offsets | 3, 4 (move rewrite) |
| 2.6 description always declared, API, Unused | 4 (JSON), 10, 11; the `Unused` difference is accepted and not tested |
| 3.1 marker, root, classification | 3, 18 |
| 3.2 other layout, half converted | 7, 13 |
| 3.3 front-matter problems | 5 |
| 3.4 removal guard | 8 |
| 4.1 per-member layout | 9 |
| 4.2 writers | 3, 4 |
| 4.2a layout-taking helpers | 1 (defaults), 4 (labels twice), 18 (messages) |
| 4.3 modified time / revision | 4 (the web app's edit sends the revision token) |
| 4.4 docs and attachments | 4 (`prependedDocs`) |
| 4.5 links and fields in one file | 4 |
| 4.6 move guard | 7 (a move with a half-converted record is refused) |
| 5.1-5.2 convert, scope | 11, 16 |
| 5.3 refusals | 13, 19 |
| 5.4 verbatim move, final newline | 11 |
| 5.5 interrupted runs | 13 |
| 5.6 setting last, restamp | 11, 13, 15 |
| 5.7 output | 11, 12 |
| 6.1-6.2 older TCW | 14, 15 |
| 7 migrate readers | 20 |
| 8 validate | 5, 7, 13, 15 |
| 9 documentation | review stage's documentation check |

## Risks

- **Large surface.** About 60 test files name the state files; every walk
  caller must pass the layout. A missed caller would treat a front-matter
  project's records as organising folders. Mitigation: AC 4 runs every
  command in both layouts, and the plan greps for every `STATE_FILES` use.
- **Losing "has no description.md".** Design 2.6 removes that finding for
  front-matter orphaned overrides. Judged acceptable: such an override still
  lacks `name`/`Status` in practice, and combining is unchanged.
- **A `---` line inside a YAML value** (in a block scalar) would end the front
  matter early. TCW never writes one; a hand-written one gives a YAML error
  under 3.3, not silent misreading of fields — but the remaining YAML lines
  would show up in the body. Documented in the guide.
- **Older TCWs** (6.1) are protected only once the version is stamped; a
  hand-set key on an older-stamped file is caught by `tcw validate` (6.2), not
  by the older TCW itself.
- **Other tools reading front matter** (static site generators) may expect
  keys like `title`; TCW's keys (`name`, `Status`) are what they are. Out of
  scope.

## Notes

- Decisions this spec made that the request left open: the key's name and
  values (`record-layout: state-file|front-matter`), the command's name
  (`tcw project convert-records`), converting with `--to` writes the setting
  last, versions on records are kept as written while the shared file's is
  restamped, and an empty front-matter body counts as a declared empty
  description.
- Review round 1 (adversarial spec reviewer, 2026-12-02, NOT DONE): every
  finding was checked against the code and accepted; the spec now covers
  half-converted folders, the move guard, field and link rewrites to one file,
  organising folders holding `description.md`, document markers and final
  newlines in converted text, Windows line endings and byte-order marks, the
  API and `Unused` effects of 2.6, matching state files' handling of YAML
  errors, restamping only towards `front-matter`, and the helpers it missed.
  Left for a separate change: whether a state file that does not parse should
  also be left out of `list` (today it stays listed).
- `walk` reading `description.md` under `state-file` (3.1) costs one small
  read per folder without a state file; judged acceptable.
- Related items: TCW-153 (a hand-quoted `tcw-version` is already kept by
  `existing_version_line`; this spec keeps that in front matter too); TCW-130
  (which broken files stop validate's other checks: Design 8.1 follows the
  current rule for state files).
