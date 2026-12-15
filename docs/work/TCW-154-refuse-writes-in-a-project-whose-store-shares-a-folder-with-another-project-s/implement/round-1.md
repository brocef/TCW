# Implement round 1 — TCW-154

Branch `fix/TCW-154`, commits `ebfd060e` (rule moved, CLI gate,
declarations), `5f76c27e` (store-layer check), `c3a36bf4` (web gate),
`d98c8e10` (documentation and records), and this round. The lifecycle was
worked by hand in a worktree; no `tcw work advance` was run.

## What was done, by plan step

1. **The rule moved.** `tcw/ownership.py` gains `SharedStore` (with each
   side's root and configured `<store>.path`), `sentence(first=…)`,
   `fix_advice()` and `shared_stores(locator, ordered=True)`, the body of
   `_store_overlaps` unchanged in what it reads and compares.
   `tcw/validate.py`'s `_store_overlaps` now maps `shared_stores(…,
   ordered=False)` to the same findings. The import check
   (`python -c "import tcw.ownership, tcw.validate, tcw.cli, tcw.serve.server"`)
   passed; `tests/test_store_addresses.py` and
   `tests/work/test_validate_work.py` passed unchanged (59 passed), which is
   AC 16.
2. **Tests first** (`tests/test_shared_store_writes.py`). Run before any
   gate existed: 45 failed, 6 passed. The failures were the bug itself, for
   example `capabilities add` in `chi`: `assert 0 == 3`, `out='chi.capabilities/do-thing'`,
   `err='wrote …/par/docs/capabilities/do-thing/description.md'`;
   `capabilities rm keep-me` in `chi`: exit 0, `removed …/par/docs/capabilities/keep-me/tcw-capability.yaml`;
   `work new`, `edit`, `advance`, `discard`, `comment`, `rename` in F-work: each exit 0
   with files written in `par`; AC 6 in `par`, AC 13 and AC 18: exit 0. AC 7
   and AC 9 failed because `refuse_shared_store` did not exist yet; AC 5, 8,
   14 and 15 passed already, as the plan expected.
3. **The check and the CLI gate.** `refuse_shared_store(active_root, stores)`
   raises `Refused` with `<sentence, active side first>, so nothing was
   changed: <fix advice> ('tcw validate' lists every shared folder)`.
   Every leaf command declares `stores_written` (48 leaves, the stub groups
   included). `_dispatch` calls the check, through `_refuse_a_shared_store`,
   after `-C` and `_check_here`, inside `clearance()`, unless the command
   declares no store or was given `--dry-run`. Registry risk checked by hand
   in a project whose `parents:` names a missing `ghost`: `capabilities add`
   and `taxonomy add` give the same message and exit 7 before and after the
   change, and `work new` succeeds in both.
4. **The parser rule** (AC 9, 10) passes. Mutations, each run: removing
   `stores_written` from `capabilities add` fails AC 10 with
   `'capabilities add: no stores_written'`; from `taxonomy list`, with
   `'taxonomy list: no stores_written'`; making the dispatcher check every
   command fails all 12 cases of AC 9.
5. **The store-layer check.** `require_clear(project_root, store, *,
   exempt=None)` and `clearance()` (a `ContextVar` of cleared
   `(resolved root, store)` pairs). Called in `find_tree_writable`,
   `FsTreeStore._write_files` (inside the `try`, so an `owned_dir` made by
   `add` is removed on refusal; skipped for `_write_project_config` through
   `config_write=True`) and `FsTreeStore._rm`; `FsWorkBackend`'s `create`
   (before the folder is made), `_write`, `_write_comment` and `move`;
   `JiraBackend`'s `create` (before the ticket is made), `update`, `comment`,
   `move`, `_item_file` and `_record`. AC 17 and 19 pass; a test also shows a
   direct Python `FsCapabilitiesStore.add` is refused. Mutations: removing
   the call from `_write_files` turns the `capabilities add` AC 17 case and
   the direct-Python case red; removing it from `FsWorkBackend._write` alone
   leaves the `work new` case green (the call in `create` still refuses),
   and removing both turns it red; adding `exempt="migrate"` in
   `tcw/locate.py` turns AC 19 red. `tests/test_ownership_sweep.py` lists the
   two new set updates in `ownership.py` as not store writes.

   **Direct writers that bypass the store methods**, from the sweep:
   - `tcw/move.py:_own_id` and `tcw/object_folders.py:move_object_folder`
     (rename and move) and `tcw/rewrite.py:rewrite_references` — declared by
     every `rename`/`move` as all three stores, and now also checked in
     `move_object` for all three stores before the move;
   - `tcw/convert_records.py:apply` — declared as taxonomy and capabilities,
     and now also checked in `run` before `apply`;
   - `tcw/work/cli.py:_Tags.write` — writes the configuration only
     (`work tags add|rm`, a non-goal);
   - `tcw/serve/files.py:write_checked` — item files and declarations,
     covered by the routes' `stores=("work",)`.
   A test patches each of `capabilities rename`, `taxonomy rename`, `work
   rename` and `project convert-records` to declare `()` and confirms each is
   still refused; removing the two added calls turns three of the four red
   (`capabilities rename` is also caught by the tree store's own methods).
6. **The web gate.** `Route.stores`, named on every write route; `_api`
   opens `clearance()` with `command_span()` and calls
   `refuse_shared_store(request.root, route.stores)` after `check_writes`
   for every write route. AC 11, 12 and 20 pass. With the router change
   stashed, the work-route and AC 12 tests fail (the capability routes were
   still refused, by the store-layer check); with the router change stashed
   and `require_clear` made a no-op, all four tests in
   `tests/serve/test_shared_store_routes.py` fail.
7. **Cost.** A parent with five children, default stores, 20 runs each in
   one child: before (the main checkout's install) `capabilities add` median
   223 ms, `capabilities list` 221 ms; after, 233 ms and 225 ms. The add is
   about 10 ms slower; the list is within noise.

**By hand.** The spec's reproduction in two scratch repositories: in `chi`,
`capabilities add do-thing` exits 3 and `capabilities rm keep-me` exits 3,
and `par/docs/capabilities` still holds `keep-me`; `tcw validate` prints the
same error as before. The web gate was not tried in a browser; the HTTP tests
send the same requests the app sends.

## Test result

The whole suite, once, from the worktree root as CI runs it
(`.venv/bin/pytest -p no:cacheprovider -rf -q`): `1 failed, 9404 passed,
118 skipped in 1473.02s`. The one failure was
`tests/test_possessive_wording.py::test_no_possessive_follows_a_quoted_name`,
caught by this change: the spec's wording `in project 'chi''s configuration`
and `both stores are project 'app''s` is the pattern TCW-132 removed. The
refusal was reworded (below), and then, run alone:
`tests/test_possessive_wording.py tests/test_shared_store_writes.py
tests/serve/test_shared_store_routes.py` — `70 passed in 18.02s`. The whole
suite was not run a second time, per the shared-machine limit.

## What the plan or spec got wrong

- **The spec's message wording breaks a standing rule.** Its
  `in project 'chi''s configuration`, `both stores are project 'x''s` and
  `in project 'b''s (<path>)` put a possessive straight after a quoted name,
  which `tests/test_possessive_wording.py` refuses (TCW-132). The refusal
  says instead `the overlap comes from '<key>: <value>' in the configuration
  of project 'chi' (<path>)`, `both stores belong to project 'app'; …`, and
  `… in the configuration of project 'a' (<path>) or '<key>' in that of
  project 'b' (<path>)`. AC 1, 6 and 13's quoted strings are met in that
  form; the spec's text was not edited in this round.
- The plan's line numbers for `tcw/move.py`'s `set_defaults` (580, 593)
  were 561 and 574; `work rename` and `work move` are declared in
  `tcw/work/cli.py`, not `tcw/move.py`.
- `JiraBackend` already took the project's root (`root=`), so it was not
  given a new `project_root` keyword; only `FsWorkBackend` was.
- `taxonomy add` takes only a name, not a path and a name, so the plan's
  `taxonomy add t` is `taxonomy add T` in the tests.
- `work discard` needs `--reason`, and `work comment` its text on standard
  input; the plan's AC 4 list omitted both, so before the fix those two
  cases would have failed for a usage error, not the bug. The test fixture
  gives both.
- `project convert-records` with no `--to` converts nothing in a fresh
  project, so the tests use `--to front-matter` to make it write.
- The plan put the store-layer check only in `_write`, `_write_comment` and
  `move` of `FsWorkBackend`; `create` makes the item folder before `_write`,
  so it is checked there too, before the folder is made, and Jira's
  `create` before its ticket is made. Renames and `convert-records` gained
  their own `require_clear` calls, as the plan allowed ("where one fits
  without restructuring").
- `require_clear` skips a root that holds no `.tcw/tcw-config.yaml`, so a
  store built over a bare folder in a test is not checked; the spec did not
  say what happens there.

## Records changed

`docs/capabilities/cli/change-objects-only-in-the-project-that-owns-them`,
`capabilities/configure-the-capabilities-store-location`,
`taxonomy/configure-the-taxonomy-store-location` and
`work/configure-the-work-store-location`, as `capabilities.yaml` declares.
No taxonomy change.

## Documentation

`docs/guide/multi-repo.md` (the refusal, its message, the two other kinds of
advice, and that `tcw migrate`'s writes are not checked);
`docs/development/use-cases.md` (UC-4's "No command writes into two projects'
stores"); `skills/configure/references/stores.md` (it said only that
`tcw validate` reports a shared store); the changelog and release-note entry
files. `docs/guide/linking-and-validation.md`'s rows are `tcw validate`'s and
stay. Not fired: `README.md`, `CONTRIBUTING.md`,
`docs/development/documentation.md` (no Markdown in a new place),
`docs/guide/jira.md` (what a command does to a ticket is unchanged; a refused
command makes no request), `examples/`, `skills/<component>/SKILL.md`.

## Rejections answered

None; this is the first round.

## Autonomous decisions

From the spec (each put to two read-only advisors):

- **Q1 — Refuse the parent side too?** Chosen: both sides, since the rule
  cannot tell which project rightly owns the folder, and the message names
  the configuration to fix.
- **Q2 — Refuse writes when a project's own stores nest?** Chosen: refuse;
  it is `tcw validate`'s rule, and such a write mixes two kinds of records.
- **Q3 — Where the check runs?** Chosen: the CLI dispatcher and the web
  router, every leaf declaring `stores_written` (including `()`), a second
  check in the store layer, and `exempt="migrate"` confined to
  `tcw/migrate/`; the message names which configuration causes the overlap.

Made in this round, without the requester:

- **Check `FsWorkBackend.create` and `JiraBackend.create` at their start?**
  Options: only `_write` (plan), or also before the folder or ticket is
  made. Chosen: also at the start. Why: otherwise a wrongly declared command
  makes and then removes a folder, or creates a Jira ticket before it is
  refused.
- **Check renames and `convert-records` in the store layer too?** Options:
  leave them to their declarations, or add `require_clear` where they write
  around the store methods. Chosen: add it (`move_object`, `convert_records.run`).
  Why: one line each, and it closes the gap Design 5 names for the commands
  that rewrite most.
- **What `require_clear` does with a root that is not a TCW project?**
  Options: raise, or skip. Chosen: skip. Why: there is no family to compare,
  and a store opened over a bare folder (in tests, or by library code) must
  keep working.
- **The message when the cause's `<store>.path` is not set** (a default
  folder that lies outside its project, through a symlink). Chosen:
  `'<store>.path' (not set)`. Why: the spec's form needs a value.
