# Plan — Refuse writes in a project whose store shares a folder with another project's

Spec: [`../spec/spec.md`](../spec/spec.md). Each step leaves the whole suite
passing. Run the suite as CI runs it, with bare `pytest` from the checkout's
root. The refactor of `tcw validate`'s rule comes first and alone, so any
change in its findings shows in the existing tests before anything new
depends on it; the CLI gate comes next, then the web gate.

## Step 1 — Move the shared-folder rule where both callers can reach it

Files changed: `tcw/ownership.py`, `tcw/validate.py`.

- In `tcw/ownership.py`, add a frozen dataclass `SharedStore` with fields
  `inner_project`, `inner_store`, `inner_folder`, `outer_project`,
  `outer_store`, `outer_folder` (strings and `Path`s) and `same: bool` (True
  for "is the same folder as", False for "lies inside"), and a method
  `sentence(first: tuple[str, str] | None = None) -> str` returning
  `the {a_store} store of project '{a}' ({a_folder}) {how} the {b_store} store
  of project '{b}' ({b_folder}); stores never nest or share a folder`. With
  `first=None` it is inner-then-outer, exactly the text `tcw validate` prints
  today (`tcw/validate.py:1061-1068`). With `first=(project, store)` naming the
  outer side, that side is put first, and `how` becomes `is the same folder
  as` when `same`, else `holds` (the outer folder holds the inner one).
- Add `shared_stores(locator) -> list[SharedStore]`: the body of
  `_store_overlaps` (`tcw/validate.py:995-1065`) moved unchanged in what it
  reads and compares, ending by returning the pairs, sorted by
  `(inner_project, inner_store, outer_project, outer_store)`, instead of
  findings. Its imports stay inside the function, as they are today, so
  `tcw/ownership.py` gains no import at module level. Record also each
  side's project root and its configured `<kind>.path` value as the rule
  read it (`None` for the default): add `inner_root`, `outer_root: Path` and
  `inner_configured`, `outer_configured: str | None` to `SharedStore`. The
  loop already holds both (`root` and `value`, `tcw/validate.py:1028-1046`);
  carry them in the `stores` tuples.
- Add `SharedStore.fix_advice() -> str`, the second part of the refusal
  (spec Design 2, "Which configuration the message names"). A side is a
  cause when its configured value is a folder address (`has_scheme`) or its
  folder is not inside its own root (`_in_folder(folder, root, …)` false).
  Three branches: same project on both sides; exactly one cause; both or
  neither. Unit-test each branch on hand-built `SharedStore` values in
  `tests/test_shared_store_writes.py`.
- **First task of this step: confirm no import loop.** Run
  `python -c "import tcw.ownership, tcw.validate, tcw.cli, tcw.serve.server"`.
- In `tcw/validate.py`, `_store_overlaps(locator)` becomes: for each pair
  from `shared_stores(locator)`, `Finding("error", _rel(pair.inner_root /
  SENTINEL, locator.root), pair.sentence())`. Keep the order the findings
  came in today: today's loop emits pairs in the order the stores were
  collected, so **do not sort in `_store_overlaps`'s path** — give
  `shared_stores` a keyword `ordered: bool = True` and call it with
  `ordered=False` from validate. (The write check sorts; validate's output
  stays byte-identical.)

Done when: `pytest tests/test_store_addresses.py tests/work/test_validate_work.py`
and the whole suite pass unchanged. Spec AC 16 and the second half of AC 7.

## Step 2 — Tests for the CLI, failing

Files created: `tests/test_shared_store_writes.py`.

Fixtures, built as `tests/test_store_addresses.py` builds its projects (the
`tcw` fixture copied from `:28-41`, `make_project` from `tests/work/projects.py`,
`set_location` from `tests/test_store_addresses.py:44-49`, `connect_projects`
from `tests/projectfiles.py:120`):

- `f_caps(tmp_path)`: `par` and `chi` as two git repositories;
  `connect_projects(par, "children", "chi")`,
  `connect_projects(chi, "parent", "par")`; `init(["taxonomy", "capabilities"], …)`
  in both; `par` gets `keep-me` with `tcw capabilities add keep-me "Keep me"`
  run in `par`; then `set_location(chi, "capabilities",
  "tcw://par.capabilities.path/")`.
- `f_work(tmp_path)`: the same two projects, `par` holding one item made by
  `tcw work new "Par item"` in `par`, then `set_location(chi, "work",
  "../par/docs/work")`.
- `snapshot(*roots) -> dict`: every file under each root, `.git` excluded,
  path to bytes.

Tests, one per spec criterion 1-8 and 13-15, each asserting the exit code,
empty standard output for a refusal, no `Traceback` in standard error, and an
unchanged `snapshot(par, chi)` for a refusal:

- AC 1 `capabilities add` and AC 2 `capabilities rm keep-me` in `chi`: exit 3,
  standard error one line, starting `tcw capabilities add: the capabilities
  store of project 'chi' (`, containing `is the same folder as the
  capabilities store of project 'par'`, `str((par / "docs" /
  "capabilities").resolve())` twice, `nothing was changed`, and `the overlap
  comes from 'capabilities.path: tcw://par.capabilities.path/' in project
  'chi''s configuration (` followed by `str(chi.resolve() / ".tcw" /
  "tcw-config.yaml")`.
- AC 3: parametrized over argument lists for `capabilities set keep-me
  --status Supported`, `capabilities reset keep-me`, `capabilities rename
  keep-me kept`, `capabilities move keep-me moved/keep-me`, `taxonomy rename
  <a term made in chi first> other`, `work rename <an item made in chi before
  the location is set> other`, `project convert-records`. Before the fix the
  ones that run today change files or exit 0; the test asserts exit 3 and an
  unchanged snapshot. A further test asserts that every leaf command whose
  `stores_written` includes `capabilities` appears in this parametrization or
  in AC 1-2 (read from the parser as in Step 4), so a later command is not
  missed.
- AC 4 in `f_work`, in `chi`: `work new "x"`, `work edit <item> --priority
  high`, `work advance <item>`, `work discard <item>`, `work comment <item>`
  (text on standard input), `work rename <item> renamed` — exit 3, unchanged.
- AC 5 in `f_caps`, in `chi`: `work new "x"` and `taxonomy add t` exit 0.
- AC 6: `capabilities add other` in `par` exits 3, standard error contains
  `the capabilities store of project 'par'` before `project 'chi'`, and
  `in project 'chi''s configuration`; after
  removing `children` from `par`'s configuration (rewrite the file with
  `tests/projectfiles.write_config_file`), the same command exits 0.
- AC 7: in `f_caps`, in `chi`, `capabilities list`, `show keep-me`, `path`,
  `search keep`, `drift`, `work list`, `taxonomy list` exit as a run with the
  check patched out does (run each twice, once with
  `monkeypatch.setattr("tcw.ownership.refuse_shared_store", lambda *a, **k: None)`,
  and compare exit code and output).
- AC 8: `work advance <item> --dry-run` and `project convert-records
  --dry-run` in `chi` do not print `share a folder`.
- AC 13: one project, `taxonomy.path` set to `docs/capabilities/terms` as
  `test_ac16_two_stores_of_one_project_may_not_nest` does; `capabilities add
  x` and `taxonomy add t` exit 3, standard error containing `both stores are
  project '` and both `taxonomy.path` and `capabilities.path`.
- AC 18: `a` and `b` side by side, `connect_projects(a, "children", "b")`,
  `connect_projects(b, "parent", "a")`, a folder `shared` beside both, and
  `set_location(a, "capabilities", "../shared")`,
  `set_location(b, "capabilities", "../shared")`; `capabilities add x` in
  `a` exits 3, standard error naming both `a`'s and `b`'s
  `.tcw/tcw-config.yaml`.
- AC 14: `workspace` and `app` as in `test_ac14_a_work_store_in_a_workspace_folder`
  (`tests/test_store_addresses.py:114`), with `connect_projects(app,
  "parent", "workspace", inherit="none")`; `work new "x"` exits 0 in each.
- AC 15: `chi` with `parents: [par]` and no `par` folder; `capabilities add x`
  in `chi`: standard error does not contain `share a folder`.

Done when: the file runs, and AC 1, 2, 3, 4, 6, 13 and 18 fail for the
reason the spec gives (exit 0 and files changed), while AC 5, 7, 8, 14 and 15
pass already. Record the failing output in the implement round.

## Step 3 — The check, and the CLI gate

Files changed: `tcw/ownership.py`, `tcw/cli.py`, `tcw/taxonomy/cli.py`,
`tcw/capabilities/cli.py`, `tcw/move.py`, `tcw/work/cli.py`,
`tcw/convert_records.py`.

- In `tcw/ownership.py`, add `refuse_shared_store(active_root: Path, stores:
  tuple[str, ...]) -> None`. Return at once when `stores` is empty. Build
  `Locator.of(active_root)`; take `shared_stores(locator)` (sorted); keep the
  pairs where `(inner_project, inner_store)` or `(outer_project,
  outer_store)` equals `(locator.project_id, s)` for some `s` in `stores`;
  for the first, raise `Refused(f"{pair.sentence(first=(locator.project_id,
  s))}, so nothing was changed: {pair.fix_advice()} ('tcw validate' lists "
  f"every shared folder)")`. The spec's message puts the clause after
  `share a folder`; join with `, so` exactly as written here. For each `s`
  in `stores` with no matching pair, record `(locator.root, s)` as cleared
  (Step 5 reads that record).
- In each parser, add `stores_written=(...)` to the leaf command's
  `set_defaults`, per the spec's Design 3 table, and `stores_written=()` to
  every other leaf's (walk the parser to list them; Step 4's test then
  confirms none is missed). The writers:
  `tcw/taxonomy/cli.py:204` (add), `:215` (set), `:239` (rm);
  `tcw/capabilities/cli.py:310` (add), `:329` (set), `:339` (reset), `:347`
  (rm); `tcw/move.py:580` (rename) and `:593` (move), which serve all three
  axes, with all three stores; `tcw/work/cli.py:937` (new), `:995` (edit),
  `:1013` (advance), `:1021` (discard), `:1027` (comment), `:1041` (rename),
  `:1060` (move), `:1128` (tickets adopt); `tcw/convert_records.py:394`
  (taxonomy, capabilities). Confirm each line still holds that
  `set_defaults` before editing; the numbers are from `9590f123`.
- In `_dispatch` (`tcw/cli.py:632-647`), after the `_check_here` block and
  before `return args.func(args)`:
  `stores = getattr(args, "stores_written", ())`, and when `stores` and not
  `getattr(args, "dry_run", False)`, call
  `refuse_shared_store(find_project_root() or Path.cwd(), stores)` — when no
  project is found, skip the call and let the command report that as it does
  today. The `Refused` it raises is turned into the line and exit 3 by the
  existing `except TcwError` (`tcw/cli.py:648-659`).
- Confirm the registry risk in the spec: in a project whose parent link names
  an unknown ID, `tcw capabilities add x` gives the same message and exit
  code with this step as at `9590f123` (run both; record the output).

Done when: `tests/test_shared_store_writes.py` passes, and the whole suite.
Spec AC 1-8, 13-15 and 18.

## Step 4 — The parser rule

Files changed: `tests/test_shared_store_writes.py`.

- `leaf_commands()`: walk `build_parser()` as the spec-time sweep did
  (recursing into each `_SubParsersAction`), yielding `(words, parser)`; the
  `Writes:` text is read from the parser's `description` with
  `re.search(r"Writes: (.*)", …)`.
- AC 10: every leaf has a `stores_written` default (read with
  `parser.get_default("stores_written")`, and a sentinel to tell "absent"
  from `()`); every leaf whose `Writes:` is not `nothing` has a non-empty
  one or its words are in `NOT_STORE_WRITES = {"work tags add", "work tags
  rm", "project new", "project provision", "migrate", "serve"}`; and every
  leaf whose `Writes:` is `nothing` has `()`.
- AC 9: with `monkeypatch.setattr("tcw.ownership.refuse_shared_store", fail)`
  where `fail` calls `pytest.fail`, run each `nothing` leaf that runs without
  required arguments in a plain project (`validate`, `taxonomy list`,
  `capabilities list`, `capabilities path`, `work list`, `work lifecycle`,
  `work docs`, `work tags list`, `project list`, `project info`, `project
  path`, `project config`) and assert `fail` was not reached. Since
  `_dispatch` imports the function at call time, patch the name where
  `_dispatch` looks it up; confirm by mutation (below).
- Mutation check, recorded in the implement round: remove `stores_written`
  from `capabilities add`'s defaults and confirm AC 10 fails naming
  `capabilities add`; remove it from `taxonomy list`'s and confirm AC 10
  fails naming `taxonomy list`; make `_dispatch` call the check for every
  command and confirm AC 9 fails.

Done when: both tests pass, and each mutation turns its test red for the
reason given.

## Step 5 — The store-layer check

Files changed: `tcw/ownership.py`, `tcw/cli.py`, `tcw/locate.py`,
`tcw/store/fs.py`, `tcw/work/open.py`, `tcw/work/fs_backend.py`,
`tcw/work/jira/backend.py`, `tests/test_shared_store_writes.py`.

- In `tcw/ownership.py`: a `contextvars.ContextVar` holding the set of
  cleared `(resolved project root, store)` pairs, and a context manager
  `clearance()` that starts an empty set and restores the previous one on
  exit. `require_clear(project_root, store, *, exempt=None)`: when `exempt`
  is `"migrate"`, return; any other non-`None` value raises `ValueError`.
  When the pair is in the set, return. Otherwise call
  `refuse_shared_store(project_root, (store,))`, which raises or records it.
  Outside any `clearance()` (a direct Python call), run the check each time
  and record nothing.
- `tcw/cli.py`: wrap `_dispatch`'s body (the `_check_here` block, the
  dispatcher's check and `args.func`) in `clearance()`.
- Call `require_clear` at the start of: `find_tree_writable`
  (`tcw/locate.py:188`, with `store.project_root` and the store's
  namespace); `FsTreeStore._write_files` (`tcw/store/fs.py:1578`) and
  `FsTreeStore._rm` (`:1610`). Give `_write_files` a keyword
  `config_write: bool = False`, passed `True` only from
  `_write_project_config` (`:1576`), which skips the check. Confirm by
  reading that `_rm_object` (`:1643`) and every record write of the
  taxonomy and capabilities stores reach one of these two.
- Give `FsWorkBackend` and `JiraBackend` a keyword `project_root: Path |
  None = None`, passed by `open_backend` (`tcw/work/open.py:121`) and
  `item_folders`; call `require_clear(self.project_root, "work")` at the
  start of `FsWorkBackend._write`, `_write_comment` and `move`
  (`tcw/work/fs_backend.py:310, 414, 474`) and of `JiraBackend.create`,
  `update`, `comment` and `move` before their first file write
  (`tcw/work/jira/backend.py:947, 955, 980, 1320` are the writes; confirm
  each belongs to one of those methods). Skip when `project_root` is
  `None` (a backend built in a test without one).
- List every remaining store write that bypasses these methods, by the
  sweep the spec's Problem names (`_atomic_write_all`, `mkdir`, `rename`,
  `unlink`, `rmtree` in `tcw/move.py`, `tcw/rewrite.py`,
  `tcw/convert_records.py`, `tcw/object_folders.py`, `tcw/work/cli.py`,
  `tcw/serve/files.py`), and record in the implement round, for each, the
  command whose declaration covers it. Add a `require_clear` call where one
  fits without restructuring; leave the rest to the declaration.
- Tests: AC 17 — patch `capabilities add`'s parser default to `()`
  (monkeypatch the `set_defaults` call's result by patching
  `build_parser`'s output in the test) and confirm exit 3, same message,
  unchanged snapshot; the same for `work new` in `f_work`. Count calls of
  `shared_stores` in a correctly declared `capabilities add` that is not
  refused (in `par` with `children` removed): 1. AC 19 — read every `.py`
  file under `tcw/` and fail on `exempt=` in a `require_clear(` call outside
  `tcw/migrate/`; call `require_clear(…, exempt="other")` and expect
  `ValueError`.
- Mutation check, recorded: remove the `require_clear` call from
  `_write_files` and confirm AC 17 for `capabilities add` goes red; remove it
  from `FsWorkBackend._write` and confirm the `work new` case goes red.

Done when: AC 17 and 19 pass, the mutations turn them red, and the whole
suite passes.

## Step 6 — The web gate

Files changed: `tcw/serve/server.py`, `tcw/serve/records.py`,
`tcw/serve/work.py`, `tcw/serve/files.py`, `tests/serve/test_route_writes.py`,
`tests/serve/test_shared_store_routes.py` (new).

- `Route` (`tcw/serve/server.py:209-220`) gains `stores: tuple[str, ...] =
  ()`, and `route()` (`:223`) a keyword `stores=()` passed through.
- Name the stores at each write route: `tcw/serve/records.py:388-389`
  `("taxonomy",)`, `:393-394` `("capabilities",)`; `tcw/serve/work.py:788,
  790, 791, 793` `("work",)`; `tcw/serve/files.py:398, 399, 401` `("work",)`.
- In `_api` (`tcw/serve/server.py:353-356`), inside `command_span()`, open
  `clearance()` around the check and the handler, so each request starts
  with nothing cleared; after `check_writes(found[0], request)`: when
  `found[0].writes is not None`, call
  `refuse_shared_store(request.root, found[0].stores)`.
- In `tests/serve/test_route_writes.py`, add AC 12: every route with `writes`
  has non-empty `stores`, and the stores are `taxonomy` for `/api/taxonomy`,
  `capabilities` for `/api/capabilities`, `work` for every other write route.
- New `tests/serve/test_shared_store_routes.py`, AC 11: `f_caps` and
  `f_work` from Step 2 (import them), served from `chi` with
  `tests/serve/conftest.py`'s `serve_project`; the write requests the spec
  lists answer `409`, body `code` `refused`, `error` containing `the
  capabilities store of project 'chi'` (or `work`), and `snapshot(par, chi)`
  unchanged; `GET /api/capabilities`, `GET /api/capabilities/<keep-me>` and
  `GET /api/work` answer as with the check patched out. AC 20: in the same
  served `chi`, a refused `POST /api/capabilities`, then `chi`'s
  `capabilities` block removed with `write_config_file`, then the same
  request answers success.

Done when: both serve test files pass, and the whole suite. Spec AC 11-12
and 20.

## Step 7 — Measure the cost

No files changed. In a scratch folder, a parent with five children, each a
git repository with default stores and `children:`/`parents:` links. Time 20
runs each of `tcw capabilities add x<n>` in one child (removing the record
between runs) and `tcw capabilities list`, at `9590f123` and with this
change. Record the medians in the implement round. Expected: the add slower
by under 50 ms, the list unchanged within noise. If the add is slower by
more, say so in the round with the numbers, and do not optimize inside this
item without a new plan step.

## Documentation Sync

Evaluated against `tcw work docs` (run the `documentation-sync` skill at the
end of implement to confirm):

- `docs/guide/<topic>.md` [Guide-Topic-Change] — fires.
  `docs/guide/multi-repo.md:489-495`: after "and `tcw validate` reports one
  that does as an error", add that every command or web save that would write
  to such a store is refused (exit 3) before it changes anything, with the
  message's shape, that the message names the configuration to fix, and
  that `tcw migrate`'s own writes are not checked (it runs before the 4.0
  configuration exists; `tcw validate` after it reports a shared folder). `docs/guide/linking-and-validation.md:299-300`: the rows
  are `tcw validate`'s and stay; no change unless the surrounding text says
  that only validate catches it (check and adjust).
- `docs/development/use-cases.md` [Project-Setup-Change] — fires. UC-4's
  requirement "No command writes into two projects' stores" (`:337-339`):
  add that a write to a store that shares a folder with another family
  project's is refused before it writes (TCW-154,
  `tcw/ownership.py`'s `refuse_shared_store`).
- `docs/changelogs/upcoming/TCW-154-refuse-writes-in-a-project-whose-store-shares-a-folder-with-another-project-s.md`
  [Any-Code-Change] — fires: `## Fixed` (writes to a shared store refused,
  CLI and web), `## Internal` (`_store_overlaps` moved to
  `tcw.ownership.shared_stores`; `stores_written` declared on every leaf
  command; `Route.stores`; `require_clear` in the store layer's write
  methods, with `exempt="migrate"`; work backends take `project_root`).
- `docs/release-notes/upcoming/<same folder name>.md` [Public-API] — fires:
  one plain paragraph: a project set up to keep its records in another
  project's folder can no longer change that project's records by accident;
  TCW refuses and says which setting to change.
- The four capability records declared in `capabilities.yaml` — update each
  body: `cli/change-objects-only-in-the-project-that-owns-them` gains a
  paragraph on the shared-store refusal (exit 3, web `409`, both projects
  named); the three `configure-the-*-store-location` records' sentence
  "`tcw validate` fails when the tree is the same folder as another store…"
  gains "and every command that would write to it is refused".
- `skills/configure/references/<document>.md` [Configuration-Key-Change] —
  does not fire: no key added or changed in meaning. Check whether the
  reference for `<axis>.path` says that sharing a folder is only reported by
  `tcw validate`; if so, bring that sentence into line.
- `skills/<component>/SKILL.md` [Skill-Driven-Component] — does not fire:
  what an agent does is unchanged; the refusal message says what to do.
- `README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`,
  `docs/guide/jira.md`, `examples/<setup>/README.md` — do not fire.

## Verification

- Step 2's failing run, recorded before Step 3.
- Step 4's three mutations and Step 5's two, recorded.
- Step 5's list of direct writers that bypass the store-layer check, each
  with the declaration that covers it.
- Step 7's timings, recorded.
- The reproduction from the spec, run again by hand against the finished
  change in two scratch repositories, with its output recorded: `add` and
  `rm` in `chi` exit 3 and `par` keeps `keep-me`.
- The web gate by hand: `tcw serve` in `chi` of the reproduction, editing a
  capability in a browser shows the refusal message and changes nothing.
