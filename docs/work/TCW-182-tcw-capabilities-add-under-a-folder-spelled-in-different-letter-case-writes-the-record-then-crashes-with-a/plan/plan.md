# Plan — tcw capabilities add under a folder spelled in different letter case writes the record, then crashes with a traceback

Spec: [`../spec/spec.md`](../spec/spec.md). Each step leaves the whole suite
passing. Run the suite as CI runs it, with bare `pytest` from the checkout's
root. The riskiest step, touching the move code, comes first and alone, so
any change it makes to a move shows in the existing move tests before
anything else changes.

## Step 1 — Move TCW-180's per-part check into a shared function

Files changed: `tcw/object_folders.py`, `tcw/move.py`.

- In `tcw/object_folders.py`, after `exact_path` (`:140-153`), add
  `spelled_part(folder: Path, part: str, given: str) -> bool`. Its body is
  the lines now at `tcw/move.py:228-250`, moved without rewording: call
  `exact_child(folder, part)`; for a string answer raise `Refused` with the
  folder message or, when `folder / found` is not a folder, the file message;
  for `True` where `folder / part` is not a folder raise `Refused` with the
  "is a file here" message; return `found is True`. `given` is what the
  messages name after `in` (today `into`). Import `Refused` from
  `tcw.errors` and `shown` from `tcw.output`.
- **First task of this step: confirm the imports make no loop.** At spec
  time `tcw/output.py` imports nothing from `tcw`, and `tcw/errors.py`
  imports only `tcw.exit`; neither reaches `tcw.object_folders`. Confirm
  this is still so, then add the imports and run
  `python -c "import tcw.object_folders, tcw.move, tcw.store.fs"` and the
  whole suite. If either import does make a loop, do not import it at module
  level in `tcw/object_folders.py`: instead have `spelled_part` return what
  it found (the entry's spelling, and whether it is a folder or a file) and
  keep the three message texts and the `Refused` in the callers
  (`tcw/move.py` and the new `_refuse_other_spelling` in step 3), with the
  wording in one small helper that both callers import and
  `tcw/object_folders.py` does not, so the words are still written once.
  Its docstring says what the three refusals are and that the answer reads
  the listing, so both kinds of disk agree (TCW-110 Design 1.1, TCW-180).
- In `_moved_to` (`tcw/move.py:226-251`), replace those lines with
  `exists = spelled_part(folder, part, into)` and keep everything after it
  (the tracker-key and in-object checks, `:252-262`) as it is. Remove
  `exact_child` from the `tcw.object_folders` import only if nothing else in
  `tcw/move.py` uses it (`_check_free` at `:296` does, so it stays).

Done when: every test that runs a move or rename passes unchanged, in
particular `tests/test_tree_move.py` (the TCW-180 cases at `:147-200` and the
rename case at `:94`), `tests/test_record_layout_move.py` and the work move
tests (`pytest tests -k "move or rename"`). Spec AC 9.

## Step 2 — Tests for `add`, failing

Files created: `tests/test_add_letter_case.py`.

Using the `tcw` fixture and the `project` and `obj` helpers from
`tests/objectcli.py`, as `tests/test_tree_move.py:11` and its `make_taxonomy`
(`:29-45`) do (a fixture returning `project(tmp_path, "demo", work={})`, with
`Auth` made by `obj(root, "capabilities", "Auth", name="Auth",
Status="Supported")` where a criterion needs it), and a `tree()` helper that
lists every path under the project's `docs/` folder, one test per spec
criterion 1-7,
each asserting the exit code, the message text the criterion names, empty
standard output, no `Traceback` in standard error, and an unchanged `tree()`
for a refusal. The module has no `skipif` and does not probe the disk
(spec AC 10). Mark the tests for criteria 1-5 and 7 `xfail(strict=True)` in
this step, with the reason "TCW-182 step 3", so the suite stays green and the
next step must turn them into passes.

Done when: the new tests xfail for the expected reason (on macOS, criteria 1
and 4 fail on the traceback and exit 1; 2, 3 and 7 on the message naming the
typed spelling; 5 on exit 1), and criterion 6's test passes.

## Step 3 — `add` walks the path on both stores

Files changed: `tcw/store/fs.py`, `tests/test_add_letter_case.py`.

- Add a private module-level function in `tcw/store/fs.py`,
  `_refuse_other_spelling(root: Path, path: str) -> None`, near
  `_check_reserved`. It walks `path`'s parts from `root`: for each part but the
  last, `if not spelled_part(folder, part, path): return` (nothing exists below
  a missing part), else go into it; for the last part, call
  `exact_child(folder, last)` and, when it returns a string `found`, raise
  `Refused(f"'{last}' in {path} differs only in letter case from {found} here "
  f"({_shown(folder / found)}), which already exists; letter case counts in an "
  f"id-path, and a folder cannot be made beside one whose name differs from it "
  f"only in letter case")`. Import `spelled_part` with the other names from
  `tcw.object_folders` (`tcw/store/fs.py:44`); `shown` is already imported
  there as `_shown` (`:51`).
- `FsCapabilitiesStore.add`: call `_refuse_other_spelling(self.root, path)`
  after the `_within_store` check (`:3241-3242`) and before
  `if d.exists() or d.is_symlink()` (`:3243`). This is after
  `path = self._inside(holder, path)` (`:3230-3231`), so `path` is the whole
  path built from `--parent`, and that is the one walked.
- `FsTaxonomyStore.add`: call `_refuse_other_spelling(self.root, full)` after
  the `_within_store` check (`:2623-2624`) and before
  `if d.exists() or d.is_symlink()` (`:2625`). `full` already includes the
  parent's folder (`:2611`).
- Add one test to `tests/test_add_letter_case.py` that the walk sees the
  `--parent` placement: with `Auth` and a hand-made organising folder
  `Auth/Sub`, `tcw capabilities add sub/x --parent Auth` exits 3 naming
  `Sub`, and writes nothing.
- Remove the `xfail` marks from step 2.

Done when: all of `tests/test_add_letter_case.py` passes, and the whole
suite passes, including the existing add tests in `tests/test_capabilities.py`,
`tests/test_capabilities_cli_contract.py` and the taxonomy add tests.

## Step 4 — The web routes

Files changed: `tests/serve/test_records.py`.

- No change to `tcw/serve/`: both routes call the changed `add` methods and
  the server already answers `Refused` with 409 (`tcw/serve/server.py:83-87`).
- Add two tests beside `test_create_a_capability` (`:127`): with a capability
  `Auth` made through the store, `records.post("/api/capabilities",
  {"path": "auth/login"})` answers 409, `code` `refused`, the error contains
  `'auth' in auth/login is spelled Auth here`, and no `login` folder exists
  under the store; and with a hand-made folder `Refunds` in the taxonomy
  store, `records.post("/api/taxonomy", {"name": "Refunds"})` answers 409
  and makes no `refunds` folder (spec AC 8).

Done when: both tests pass.

## Step 5 — Documentation Sync

Evaluated against `tcw work docs`:

- **The capability records** (declared in `capabilities.yaml`):
  - `docs/capabilities/capabilities/add-a-capability/description.md`, first
    paragraph, after "A path already taken is refused (exit 3) and writes
    nothing": add that a path one of whose folders exists spelled in other
    letter case is refused the same way, naming the folder as it is spelled
    on disk, on every kind of disk.
  - `docs/capabilities/taxonomy/add-a-term/description.md`, second paragraph,
    after "it also refuses a name already taken (exit 3)": the same sentence
    for a term's folder.
- **`docs/release-notes/upcoming/<folder>.md` [Public-API] — fires.** New
  file `docs/release-notes/upcoming/TCW-182-tcw-capabilities-add-under-a-folder-spelled-in-different-letter-case-writes-the-record-then-crashes-with-a.md`,
  under a fixes heading: adding a capability or term under a folder typed in
  other letter case is refused, naming the folder's spelling, instead of
  crashing after writing the record (macOS) or making a second folder (Linux).
- **`docs/changelogs/upcoming/<folder>.md` [Any-Code-Change] — fires.** New
  file of the same name under `docs/changelogs/upcoming/`: `## Fixed` for the
  two `add` methods and the web routes; `## Internal` for
  `object_folders.spelled_part`, moved out of `move._moved_to`.
- **`docs/guide/<topic>.md` [Guide-Topic-Change] — fires.**
  `docs/guide/linking-and-validation.md:22-25` says an id-path "is matched
  exactly, letter case included, even on a disk that ignores case": add that
  `tcw taxonomy add` and `tcw capabilities add` refuse a path one of whose
  folders exists in other letter case (exit 3), naming the folder as spelled.
  `docs/guide/work.md:485-491` (work moves) and
  `docs/guide/taxonomy-and-capabilities.md:426` (record files) are about
  other commands and do not change.
- **`skills/<component>/SKILL.md` [Skill-Driven-Component] — does not
  fire.** What an agent must do does not change: it should spell paths as
  they are, which it already must; the refusal says how.
- **`README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`,
  `docs/guide/jira.md`, `examples/<setup>/README.md`,
  `skills/configure/references/`, `docs/development/use-cases.md`** — do not
  fire: no installation, workflow, file layout, Jira behavior, example
  command, configuration key or setup changes.

Done when: `tests/test_documentation_layout.py`,
`tests/test_documented_cli_surface.py` and `tcw validate` pass.

## Verification

- Run the spec's QA plan by hand on macOS in a new scratch project, with the
  `tcw` from this checkout, and record the output in the implement round.
- Linux: the tests make no assumption about the disk, so the CI run on
  `ubuntu-latest` is the check on a disk that respects case. Read that run's
  result for `tests/test_add_letter_case.py` before review; a local green
  run on macOS says nothing about Linux.
- QA step 5 (creating from the `tcw serve` page) checks that the page shows
  the 409 message; step 4's tests cover the route but not the page.
