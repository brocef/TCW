# Plan — A move `--into` a folder spelled in different letter case reports one identifier and writes to another

The spec is `../spec/spec.md`. Two steps of tests and code, one of records,
then the documentation. The suite passes after each step except Step 1, whose
new tests are meant to fail until Step 2.

The change is in TCW's own code (`tcw/move.py`), so the item is driven by hand
while it is made (this repository's `CLAUDE.md`, "do not drive the lifecycle
with the `tcw` CLI while TCW's own code is being changed"): move the ticket in
Jira to the `implement` status before Step 2, and do what the skipped hooks
would have done.

None of the new tests probes the disk or skips: each must run, and pass, both
on macOS (a disk that ignores letter case) and in CI on `ubuntu-latest` (one
that respects it). That is how criterion 5 is met; no disk image or
simulation is needed, because the change decides from `os.listdir` alone.

## Step 1 — Write the failing tests first

**Changes:** `tests/test_tree_move.py`, `tests/work/test_move.py`,
`tests/work/jira/test_jira_move.py`.

1. In `tests/test_tree_move.py`, after
   `test_a_move_to_where_the_object_already_is_says_so`, add a helper and
   three tests. The `taxonomy` fixture already holds the terms `vocab`,
   `invoice`, `invoice/refund` and `pay`, and the capabilities `cli` and
   `cli/x`, all in lower case.

   ```python
   def tree(root):
       """Every file's bytes and every folder, by its name as the disk lists
       it, so a folder made empty, or spelled differently, is a change."""
       return {str(p.relative_to(root)): (p.read_bytes() if p.is_file() else None)
               for p in sorted(root.rglob("*")) if ".git" not in p.parts}


   SPELLED = "letter case counts in an id-path, so give it as"
   ```

   `test_into_a_folder_spelled_in_other_letter_case_is_refused(tcw, taxonomy, argv, said)`,
   parametrized over:

   | `argv`                                                          | `said`                                                                    |
   | --------------------------------------------------------------- | ------------------------------------------------------------------------- |
   | `["capabilities", "move", "Web", "--into", "auth"]`             | `'auth' in auth is spelled Auth here (docs/capabilities/Auth); letter case counts in an id-path, so give it as Auth` |
   | `["capabilities", "move", "cli/x", "--into", "CLI"]`            | `'CLI' in CLI is spelled cli here (docs/capabilities/cli)`                |
   | `["taxonomy", "move", "vocab", "--into", "INVOICE"]`            | `'INVOICE' in INVOICE is spelled invoice here (docs/taxonomy/invoice)`    |
   | `["taxonomy", "move", "vocab", "--into", "demo.taxonomy/Invoice"]` | `'Invoice' in demo.taxonomy/Invoice is spelled invoice here`           |
   | `["taxonomy", "move", "pay", "--into", "INVOICE/stuff"]`        | `'INVOICE' in INVOICE/stuff is spelled invoice here`                      |
   | `["taxonomy", "move", "invoice/refund", "--into", "Invoice"]`   | `'Invoice' in Invoice is spelled invoice here (docs/taxonomy/invoice)`    |

   Body: first `obj(taxonomy, "capabilities", "Auth", name="Auth",
   Status="Supported")` and `obj(taxonomy, "capabilities", "Web", name="Web",
   Status="Supported")` (not `Cli`: on a disk that ignores case, `obj`'s
   `mkdir(exist_ok=True)` would write into the fixture's `cli`), then
   `before = tree(taxonomy)`, run the command, and assert
   `result.code == 3`, `said in result.err`, `SPELLED in result.err`,
   `"docs/taxonomy/Invoice/refund" not in result.err`, `result.out == ""`,
   and `tree(taxonomy) == before`.

   `test_into_a_folder_spelled_as_on_disk_still_moves(tcw, taxonomy)`: make
   `Auth` and `Web` as above, run
   `["capabilities", "move", "Web", "--into", "Auth"]`, and assert exit 0,
   `result.out.splitlines() == ["demo.capabilities/Web -> demo.capabilities/Auth/Web"]`,
   and `"docs/capabilities/Auth/Web" in tree(taxonomy)`. This one passes
   before and after Step 2; it guards criterion 6.

2. In `tests/work/test_move.py`, after `test_into_takes_an_object_address`,
   add the same `tree` helper and
   `test_into_a_folder_spelled_in_other_letter_case_is_refused(tcw, board, into, part, spelled)`,
   parametrized over `(E.upper(), E.upper(), E)`, `("archive", "archive",
   "Archive")` and `("archive/sub", "archive", "Archive")`. Body:
   `(board / "docs/work/Archive").mkdir()`, `before = tree(board)`, run
   `["work", "move", B, "--into", into]`, and assert exit 3,
   `f"{part!r} in {into} is spelled {spelled} here (docs/work/{spelled}); letter case counts in an id-path, so give it as {spelled}"`
   in standard error, and `tree(board) == before`.

3. In `tests/work/jira/test_jira_move.py`, after
   `test_into_a_key_no_item_carries_is_not_found`, add
   `test_into_a_folder_spelled_in_other_letter_case_sets_no_ticket(tcw, jira_project)`:
   `epic_key, epic = jira_project.item("Epic", "e")`,
   `a_key, a = jira_project.item("A", "a")`, run
   `["move", a_key, "--into", epic.upper()]`, and assert exit 3,
   `f"is spelled {epic} here" in result.err`, the item's state file still at
   `jira_project.work / a / ITEM_STATE`, its ticket's `TCW Item` still
   `wid(a)`, and no `PUT` in `jira_project.fake.log`.

**Done when:** on macOS, `pytest tests/test_tree_move.py tests/work/test_move.py
tests/work/jira/test_jira_move.py` shows exactly 10 new failures (6 + 3 + 1),
and `test_into_a_folder_spelled_as_on_disk_still_moves` and every other test
passing. Read why each failed: the `--into auth`, `INVOICE`, `CLI`, `archive`
and Jira cases because the command exited 0 and moved something; the
`--into Invoice` case because its message names `docs/taxonomy/Invoice/refund`.
This step was dry-run at spec time in a scratch copy of the repository, with
exactly these results.

## Step 2 — Refuse a destination part spelled in other letter case

**Changes:** `tcw/move.py`, in `_moved_to` only.

Replace the line (today `tcw/move.py:216`)

```python
        exists = (folder / part).is_dir() and exact_child(folder, part) is True
```

with

```python
        found = exact_child(folder, part)
        if isinstance(found, str):
            # TCW-110 Design 1.1: an id-path is spelled exactly; a part that
            # matches a folder only when case is ignored would print one
            # identifier and land in the other folder on a disk that ignores
            # case, or make a second folder beside it on one that does not.
            raise Refused(f"{part!r} in {into} is spelled {found} here "
                          f"({shown(folder / found)}); letter case counts in an "
                          f"id-path, so give it as {found}")
        exists = found is True and (folder / part).is_dir()
```

It stays after the fixed-folder and reserved-name checks and before the
tracker-key check, so those keep their exit-2 messages. `Refused` and `shown`
are already imported. Add to `_moved_to`'s docstring: "A part of `--into`
that matches an existing entry only when letter case is ignored is refused
(exit 3), naming the entry as spelled (TCW-180)." `_check_free` is not
changed.

**Done when:** the Step 1 tests pass; then, as a mutation check, put the old
line back, see the 10 go red again for the reasons above, and restore the
change. The full suite passes when run as CI runs it (bare `pytest`, from the
repository's root), in particular
`test_a_rename_onto_a_case_variant_names_the_folder_as_spelled`,
`test_ac13_destinations_refused_as_usage_errors`,
`test_into_a_lower_case_key_shape_is_an_id_path` and its Jira twin, and
`test_into_an_existing_key_shaped_folder_is_a_path_segment`. At spec time
every test file that runs a move was run in a scratch copy with this change
and these tests (see Verification), and passed; the full suite was not, so it
must be run here.

## Step 3 — Record the capability change

**Changes:** `docs/capabilities/work/move-a-work-item/description.md`, the one
record declared in `capabilities.yaml`.

In its second paragraph, after "... or one that already holds a folder of that
name, is refused before anything is written.", add: "So is a destination that
names an existing folder in other letter case, such as `archive` for
`Archive`: the refusal names the folder as it is spelled." Change no status
or other field. The term's and capability's records,
`taxonomy/rename-or-move-a-term` and `capabilities/rename-or-move-a-capability`,
already say they follow this capability's rules and are not changed.

**Done when:** `tcw validate` reports 0 errors (it reads files and does not
drive the lifecycle, so it may be run with the changed code in place).

## Documentation Sync

Evaluated against every entry `tcw work docs` prints:

| Entry | Fires? | What to do |
| --- | --- | --- |
| `docs/changelogs/upcoming/<folder>.md` [Any-Code-Change] | Yes | Create `docs/changelogs/upcoming/TCW-180-a-move-into-a-folder-spelled-in-different-letter-case-reports-one-identifier-and-writes-to-another.md` with a `## Fixed` entry: `_moved_to` (`tcw/move.py`) refuses, with exit 3, an `--into` part that `exact_child` finds only when letter case is ignored, naming the entry as spelled on disk. Before, such a part was taken for a missing organising folder: on a disk that ignores case the folder landed in the existing folder while the printed identifiers, rewritten references and Jira `TCW Item` values used the typed spelling, and a later part skipped the "inside an object's folder" check; on a disk that respects case a second folder differing only in case was made. Covers `tcw taxonomy move`, `tcw capabilities move` and `tcw work move`. |
| `docs/release-notes/upcoming/<folder>.md` [Public-API] | Yes | Create `docs/release-notes/upcoming/TCW-180-a-move-into-a-folder-spelled-in-different-letter-case-reports-one-identifier-and-writes-to-another.md` with a `## Fixes` entry in plain words: moving a term, capability or work item `--into` a folder typed with different capital letters from the folder that exists (such as `auth` for `Auth`) is now refused, writes nothing, and says how the folder is spelled. Before, on a Mac or Windows machine the command printed a name that did not match where the record went and could rewrite links to that wrong name; on Linux it made a second folder differing only in capitals. |
| `docs/guide/<topic>.md` [Guide-Topic-Change] | Yes, `docs/guide/work.md` only | In the `tcw work move` bullet (`docs/guide/work.md:410-414`), which lists the move's refusals, add after the tracker-key clause: "and a folder typed in other letter case than one that exists (`archive` for `Archive`) is refused with exit code 3, naming the folder as it is spelled". `docs/guide/taxonomy-and-capabilities.md` ("Renaming and moving") lists no refusals and `docs/guide/linking-and-validation.md:24-25` already says id-paths match letter case exactly, so neither changes. |
| `skills/<component>/SKILL.md` [Skill-Driven-Component] | Yes, `skills/work/references/commands.md` only | Its "Renaming and moving an item" paragraph (`skills/work/references/commands.md:122-125`) lists the tracker-key refusal; add "or a folder typed in other letter case than one that exists: that is refused with exit 3, naming the folder as spelled". The `taxonomy`, `capabilities` and `work` `SKILL.md` files name the commands without their refusals, so they do not change. |
| `README.md` [Public-API] | No | Its command tables (`README.md:388`, `455`, `653`) say what `move` does, not its refusals. |
| `docs/guide/jira.md` [Jira-Change] | No | A correctly spelled move sets tickets exactly as before; a mistyped one is now refused before any Jira request, and the guide lists no move refusals. |
| `skills/configure/references/<document>.md` [Configuration-Key-Change] | No | No configuration key changes. |
| `docs/use-cases.md` [Project-Setup-Change] | No | No setup behaves differently beyond the refusal, and no new setup was found (spec, Use cases). |

Invoke the `documentation-sync` skill at the end to confirm this table.

## Verification

Beyond the tests, rerun the spec's reproduction with the changed code in a
fresh scratch project outside the repository (`tcw project new --id demo`;
capabilities `Auth`, `Cli`, `Web`; terms `invoice`, `invoice/refund`,
`ledger`, `pay`; three work items, one moved `--into Archive`; all committed):

- `tcw capabilities move Cli --into auth`, `tcw taxonomy move ledger --into
  INVOICE`, `tcw taxonomy move pay --into INVOICE/stuff`, `tcw taxonomy move
  invoice/refund --into Invoice` and `tcw work move <item> --into archive`
  each exit 3 with the new message, and `git status` shows nothing changed;
- the same moves spelled as on disk succeed as before.

The disk that respects case is covered by CI on `ubuntu-latest`; check that
the CI run for the change shows the new tests passed there, not skipped.

The tests cannot judge whether the message reads well to a person; qa judges
that from this run's output (`resources/qa-plan.md`).

**Done at spec time (evidence for the plan, not a substitute for Steps 1 and
2):** the change and the tests above were applied to a scratch copy of the
repository at `e47ec0e0`. The 10 new tests failed without the change and
passed with it; `tests/test_tree_move.py`, `tests/work/test_move.py` and
`tests/work/jira/test_jira_move.py` passed in full with it, and so did every
other test file that runs a move (`tests/test_cli_contract.py`,
`tests/test_docs_describe_3_0.py`, `tests/test_ownership_sweep.py`,
`tests/test_owning_project.py`, `tests/test_taxonomy.py`,
`tests/migrate/test_migrate_f_single.py`) with `tests/test_object_folders.py`
and `tests/test_object_folder_sweep.py`: 547 passed. The full suite was not
run there (it takes far longer than the spec stage allows) and is left to
Step 2.

## Coverage of the acceptance criteria

| Criterion | Step |
| --- | --- |
| 1 (capabilities, typed lower, on disk upper) | Step 1 item 1 row 1, Step 2 |
| 2a to 2d (taxonomy: plain, full identifier, deeper part, already-there case) | Step 1 item 1 rows 3 to 6, Step 2 |
| 3 (work, files backend) | Step 1 item 2, Step 2 |
| 4 (work, Jira: no ticket set) | Step 1 item 3, Step 2 |
| 5 (both kinds of disk) | no skip in any new test; CI on `ubuntu-latest` (Verification) |
| 6 (correct spelling unchanged) | Step 1's `..._still_moves`, Step 2's full suite |
| 7 (tests red before the change) | Step 1's "Done when", Step 2's mutation check |
