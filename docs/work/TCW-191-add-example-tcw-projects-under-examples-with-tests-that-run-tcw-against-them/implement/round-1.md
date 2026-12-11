# Implement round 1

## What was done, by plan step

1. **The test module and guard tests** (`77cf0d8d`): `tests/test_examples.py`,
   with the guard tests that run in place: every project validates with no
   error or warning, IDs are unique and none is `tcw`, no hook runs git,
   every `tcw` in a README follows a `cd` into a project or uses `tcw -C`
   with one, prompt files sit under `.tcw/prompts/`, and every
   `tcw-version` is a 4.x no newer than the package's.
2. **`unary/bookshelf`: taxonomy and capabilities** (`70f8aac6`), rows 1, 2
   and 33.
3. **bookshelf's configuration** (`9508e601`): stage prompt bindings, a
   `pre` and a `post` hook, a procedure, tags, documentation entries and
   hook limits, rows 5-9 and 11.
4. **bookshelf's work items** (`7f19f6ce`): an item at every stage with
   their details, and the gates, forced moves, discarding and reopening,
   renaming and moving, rows 3, 4 and 34-37.
5. **The personal configuration template and `examples/unary/README.md`**
   (`d6f0047d`), row 10.
6. **`simple-inheritance`** (`49245de0`, by a subagent): `recipes` and
   `recipes-mobile`, rows 13-22, and their README.
7. **`complex`** (`41cd8efb`, by a subagent): `company`,
   `libraries/payments`, `shop`, `shop-web` and `shop-mobile`, rows 23-32,
   and their README. Before its tests were written, `tcw validate` in all
   five printed no warning D2.1 does not account for. The step stayed
   within one review's size, so it was not split.
8. **The index and the documentation entry** (`679c2561`, `a857cb66`):
   `examples/README.md`, with D5's warning near the top, and the
   `examples/<setup>/README.md` entry (trigger `Public-API`) under
   `work.documentation` in `.tcw/tcw-config.yaml`.
9. **Documentation entries** (`679c2561`): only the changelog entry fires;
   `docs/changelogs/upcoming/TCW-191-….md` is written. The other entries
   were checked as plan step 9 lists them and none fires: nothing in the
   installed `tcw`, the guides, the skills, the configuration keys or the
   project setups changed, and pointing `README.md` and the guides at the
   examples is TCW-192.
10. **The gap the spec review found** is filed as
    `tcw.work/TCW-198-make-capabilities-add-refuse-a-partial-or-blocked-status-without-gaps-instead-of-writing-a-record-validate`
    (`f05ba562`), tagged `capabilities` and `bug`, after reproducing it in
    a scratch project.

## Test result

Bare `pytest -q` from the repository root, run just now on `a857cb66`:
**9094 passed, 115 skipped**. `git status` afterwards shows no change under
`examples/` (C6).

The run before it, on `679c2561`, failed two tests, both caused by step 8
and fixed in `a857cb66`:

- `tests/test_repo_lifecycle.py::test_the_documentation_entries_are_those_of_design_6_4`
  pins this repository's documentation entries; the new entry is added to
  its expected set, since adding it is what Design 6 asks for.
- `test_documented_verbs_and_flags_exist[examples/README.md]` refused
  `tcw -C <project folder>` as a placeholder phrase; the index now gives a
  real folder.

Checked by hand, as the plan's Verification section asks:

- **A fresh clone (C4).** Cloned into a scratch folder with its own virtual
  environment; `tcw -C <path> validate` for all eight projects, with no
  `TCW_*` variable set, each exits 0 with "0 errors, 0 warnings, 0
  unresolved".
- **Criterion 3's removals.** Steps 6 and 7 made each row's Removal edit,
  saw its test fail for the reason the row names, and restored the files:
  rows 13, 14, 15, 16, 17, 19, 21 and 22, and rows 23, 24, 25, 27, 28, 29,
  30 and 32. Rows 18 and 20 were not tried, and no record says whether the
  removals for rows 1-11 and 33-37 were tried when steps 2-5 were built.
  Review makes every one, as the plan's Verification section asks.
- **The public-repository rule.** The new files hold no private project
  names, people's names, home-folder paths or Jira site addresses.

## What the plan or spec got wrong

Each is corrected in place, in a "Corrected at implement" note in the plan
step it belongs to.

- **Row 1:** no taxonomy entry carried a label; the vocabulary terms now
  carry an `area` label. A label is written `K=V`.
- **Row 2:** `Roles` and `When` name capabilities (`roles/…`,
  `conditions/…`), not free text, and `Superseded by` must name a
  capability that already exists.
- **Rows 9 and 11:** an override variable may set only a key a personal
  file may set, and `work.hooks.timeout` is shared, so row 9 sets the
  timeout in the copy's configuration and row 11 uses
  `TCW_USER_NAME__BOOKSHELF` and checks that a shared key is refused. The
  spec's Design 4 is corrected to match.
- **Rows 34 and 37:** the completion gate is shown by an accepted qa round
  over a missing review round; `move` takes `--into` or `--top`, not a
  destination.
- **READMEs:** one short section per row instead of a table, because a table
  cell cannot hold the code block C12 needs.
- **Step 6:** tags are added with `tcw work tags add`, which writes
  `- inherit: true` itself in a project with parents; `project info` gives a
  parent's folder only in `--json`; row 17 needed the parent's
  `view-a-recipe` to list a document so the child's Priority-only override
  has one to keep; after `reset` or `taxonomy rm` a plain `show` exits 4
  and asks for `--scope up`; drift lines name full identifiers.
- **Step 7:** `payments` needs its own manifest placing `company` (the
  spec's Design 1 is corrected); `shop`'s own `checkout/pay` is made with
  `set` and its name written by hand, since `add` refuses an inherited path;
  `shop-web`'s tags keep `- inherit: true`, so that its link's `inherit:`
  is what keeps `shop`'s tags out and row 27 can fail; row 26's test sets
  `TCW_PROJECT_COMPANY` as well (the spec's Design 4 is corrected);
  `work new --parent` naming another project's item puts the new item at the
  top of the work folder.

## Records changed

None. `capabilities.yaml` declares no new, changed or removed capability:
the examples are fixtures inside the repository, not part of the installed
`tcw`.

## Rejections answered

None; this is the first round.

## Outside this item

- `tcw validate` at the repository root reports one error that predates
  this item: `docs/work/TCW-194-…/design.md` is not in that item's
  `resources/`. It comes from the TCW-194 to TCW-197 session's commits and
  will block this item's move into `completed` until it is fixed there.
- The binding-kinds table in `skills/configure/references/work.md`, around
  lines 232-243, is broken by a paragraph placed in the middle of it. That
  file is in the TCW-197 session's area and is left to it.
