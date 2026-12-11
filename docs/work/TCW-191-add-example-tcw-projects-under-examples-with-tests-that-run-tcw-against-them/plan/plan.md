# Plan — Add example TCW projects under examples/ with tests that run tcw against them

Design numbers (D1-D7), rows (R1-R37) and criteria (C1-C12) are the spec's.
All work is on `main`. Bare `pytest` passes after every step.

**How the content is made.** Every object a command can make is made with
`tcw`, run inside the project folder, with `TCW_NO_PERSONAL_CONFIG=1` set and
no `--assign-me` (D1). Only what no command sets is written by hand: the
configuration under `work`, `parents:`, `children:`, manifests, hook and
prompt files, READMEs, stage documents and rounds, and `prependedDocs` and
`appendedDocs`. Keys and binding kinds are written as
`docs/guide/configuration.md` ("Stages and their bindings", "How hooks run",
"Declaring which documents track which changes") and
`skills/configure/references/work.md` give them. Wherever a step below says
"configure", that is the reference.

**Writing commands during building.** Every command in these steps runs inside
a project folder under `examples/`, never in `examples/` or a setup folder,
where it would reach this repository's own Jira-backed project (D5).

**Commits.** One commit per step, made by hand (TCW never commits). Item
folders under `examples/` are committed like any other files.

## Steps

### 1. The test module and the guard test (D4, C1, C4, C5, C7, C9, C11, C12)

Create `tests/test_examples.py` with:

- `EXAMPLES = REPO / "examples"`, and `PROJECTS`, a dict from project ID to
  its folder under `examples/`. It starts empty and each later step adds its
  projects.
- `copy_setup(setup, dest)`: copies the files that `git ls-files --cached
  --others --exclude-standard -- examples/<setup>` lists, keeping their paths
  below `examples/<setup>`, into `dest` (D4, point 1).
- the `tcw` fixture, imported from `tests/objectcli.py`.
- `test_12_every_project_validates`: parametrized over `PROJECTS`. Runs
  `tcw -C <folder> validate` **in place** and asserts exit 0 and no line
  starting `error:` or `warning:` on standard output or standard error.
- `test_project_ids_unique_and_not_tcw`: reads every
  `examples/**/.tcw/tcw-config.yaml`, asserts the IDs are unique, none is
  `tcw`, each folder's name is its ID, and no folder directly under
  `examples/` or a setup folder holds `.tcw/` (C1, C7).
- `test_hooks_run_no_git`: for every `examples/**/.tcw/hooks/*.sh`, no line
  whose first word, or whose first word after `;`, `&&`, `||` or `|`, is
  `git` (C5).
- `test_readme_commands_run_in_a_project`: for every `examples/**/README.md`,
  in each fenced code block, every line starting `tcw ` either uses `-C`
  with a folder that exists and holds `.tcw/tcw-config.yaml`, or comes after
  a `cd <folder>` line in the same block whose folder does (C12). The folder
  is read relative to the repository root, so READMEs write paths from there
  (`cd examples/unary/bookshelf`).
- `test_prompt_files_under_prompts`: every `file:` binding in an
  `examples/**/.tcw/tcw-config.yaml` names a path under `.tcw/prompts/`, and
  every `command:` and `generate:` binding runs `sh` on a script under
  `.tcw/hooks/` or `.tcw/prompts/` (C5, C11).
- `test_tcw_versions`: every `tcw-version:` under `examples/` is 4.x and no
  newer in major and minor than `tcw.__version__`; every one under
  `examples/complex/shop-web/` is at least 4.3.0 (C9).

Until step 2 adds a project, `PROJECTS` is empty and there is no
`examples/` folder: the parametrized test has no cases and the others find
no files, so they pass without checking anything. Step 2 adds
`test_examples_present`, asserting that `examples/` exists and that every
project folder under it is in `PROJECTS`, so a project added later without
an entry fails.

Done when: `pytest tests/test_examples.py` passes.

### 2. `unary/bookshelf`: the project, taxonomy and capabilities (R1, R2, R33)

```sh
mkdir -p examples/unary/bookshelf && cd examples/unary/bookshelf
tcw project new --id bookshelf
```

Set `tcw-version: 4.3.0` in `.tcw/tcw-config.yaml` if `project new` wrote a
different 4.x version. Add `examples/unary/bookshelf/.gitignore` holding
`resources/moves.log` with a leading `**/`.

Taxonomy (`tcw taxonomy add`):

| Path | Kind | Name | Notes |
| --- | --- | --- | --- |
| `book` | vocabulary | Book | `--label area=catalogue` |
| `member` | vocabulary | Member | `--label area=lending` |
| `shelf` | vocabulary | Shelf | `--label area=catalogue` |
| `loan` | vocabulary | Loan | `--label area=lending` |
| `loan/due-date` | vocabulary | Due date | under `loan` (`--parent loan`); `--label area=lending` |
| `lending` | feature | Lending | `--vocab loan --vocab book --vocab member` |
| `catalogue` | feature | Catalogue | `--vocab book --vocab shelf` |

(Corrected at implement: the first draft's "Label" column was the entry's
name, and no entry carried a label, which row 1 asks for. The vocabulary
terms now carry an `area` label.)

Capabilities (`tcw capabilities add <path> "<name>" --status <s>`, body on
stdin, then `tcw capabilities set --field` for the other fields):

| Path | Name | Status | Other fields |
| --- | --- | --- | --- |
| `roles/member` | Member | Supported | the role `Roles` points at |
| `conditions/book-on-shelf` | The book is on its shelf | Supported | the condition `When` points at |
| `lending/borrow-a-book` | Borrow a book | Supported | Subject [loan, book]; Feature lending; Priority P0; Lifecycle Stable; Roles `roles/member`; When `conditions/book-on-shelf` |
| `lending/borrow-a-book/renew` | Renew a loan | Partial | under `lending/borrow-a-book`; Gaps "a loan can be renewed only once" |
| `lending/reserve-a-book` | Reserve a book | Missing | Priority P2; Feature lending |
| `lending/fines` | Pay a late fine | Blocked | Blocked by `lending/reserve-a-book` |
| `catalogue/search-the-catalogue` | Search the catalogue | Supported | Lifecycle Deprecated; Superseded by `catalogue/find-a-book` |
| `catalogue/find-a-book` | Find a book | Supported | Lifecycle Experimental; Feature catalogue; its body links to `tcw://bookshelf.taxonomy/book` and `tcw://bookshelf.capabilities/catalogue/search-the-catalogue` (R33) |
| `catalogue/print-labels` | Print shelf labels | Omitted | |

`add --status Partial` writes a record that `validate` refuses until `Gaps`
is set (the gap the spec's Notes name), so set `Gaps` straight after, and
likewise `Blocked by` for `Blocked`.

(Corrected at implement: `Roles` and `When` are references, not free text.
`set` refuses a `Roles` value that is not a `roles/…` capability and a `When`
value that is not a `conditions/…` capability (`_ref_input`,
`tcw/store/fs.py`), so the first draft's "Roles member; When 'the book is on
its shelf'" was refused. The two capabilities they point at are added above.
`Superseded by` must name a capability that already exists, so
`catalogue/find-a-book` is added before `search-the-catalogue`'s field is
set.)

Tests (`tests/test_examples.py`; each on a copy of `unary` unless it says
"in place"): add `bookshelf` to `PROJECTS`, add `test_examples_present`
(step 1), and

- `test_01_taxonomy`: `tcw taxonomy list` names all seven paths; `tcw
  taxonomy show loan/due-date` names its parent; `show lending` says it is
  a feature; `taxonomy list --label area=lending` includes `loan`.
- `test_02_capabilities`: `tcw capabilities list --status <s>` returns at
  least one path for each of the five statuses; `show
  lending/borrow-a-book/renew` prints `Gaps`; `show lending/fines` prints
  `Blocked by`.
- `test_33_tcw_links`: `tcw validate` in the copy passes; after replacing
  the first link's target with `tcw://bookshelf.taxonomy/no-such-entry`,
  `validate` exits 1 and names it.

Done when: step 1's tests and these pass, including the guard test on
`bookshelf` in place.

### 3. `unary/bookshelf`: configuration, hooks and prompts (R5-R9, R11)

Write `.tcw/tcw-config.yaml`'s `work` section:

- `tags`: `bug`, `feature`, `docs`.
- `hooks`: `timeout: 60`, `output-cap: 16384` (R9).
- `documentation`: `README.md` (trigger `Public-API`) and
  `docs/changelog.md` (trigger `Any-Code-Change`), each with a one-line
  description; create `docs/changelog.md` with one heading (R8).
- `stages`:
  - `request.prompt`: `inherit: true`, then a `blob:` of one sentence.
  - `spec.prompt`: `inherit: true`; `file: .tcw/prompts/spec.md`; a `blob:`
    with `when: {tags: [bug]}` ("For a bug, start with the steps that
    reproduce it."); a `blob:` with `when: {not-tags: [bug]}` ("Name the
    member or librarian the change is for.") (R5).
  - `plan.pre`: `command: sh .tcw/hooks/require-acceptance-criteria.sh`
    (R6). `plan.prompt`: `inherit: true`, then `generate: sh
    .tcw/prompts/plan-context.sh` (R5).
  - `implement.prompt`: `inherit: true`, then `file:
    .tcw/prompts/implement.md`.
  - `review.prompt`: `inherit: true`, then `skill: code-review` (R5).
  - `post`, on every stage from `request` to `discarded` that takes one:
    `command: sh .tcw/hooks/log-move.sh` (R6).
- `procedures.create-work`: `inherit: true`, then `file:
  .tcw/prompts/create-work.md` (R7).

Files:

- `.tcw/hooks/require-acceptance-criteria.sh`: exits 0 when
  `"$TCW_ITEM_PATH/spec/spec.md"` has a line `## Acceptance criteria`;
  otherwise prints "the spec has no '## Acceptance criteria' section" to
  standard error and exits 1. Writes nothing (D3, rule 2).
- `.tcw/hooks/log-move.sh`: `mkdir -p "$TCW_ITEM_PATH/resources"`, then
  appends `<TCW_FROM_STAGE> -> <TCW_STAGE>` and a newline to
  `"$TCW_ITEM_PATH/resources/moves.log"`.
- `.tcw/prompts/spec.md`: two sentences of project spec guidance.
- `.tcw/prompts/plan-context.sh`: prints "Prompt files in .tcw/prompts:"
  followed by the file name of each `*.md` file in
  `$TCW_CONFIG_DIR/.tcw/prompts`, so the output uses the variable and names
  no absolute path (R5).
- `.tcw/prompts/implement.md`: one paragraph, then
  `{{tcw:request}}No request was written.{{/tcw:request}}` and
  `{{tcw:documentation}}` … `{{/tcw:documentation}}` around a sentence (R5,
  R8).
- `.tcw/prompts/create-work.md`: two sentences added to the procedure.

Tests:

Each test in this step makes the items it needs with `tcw work new` in its
own copy, so it does not depend on step 4's items.

- `test_05_stage_prompt_bindings`: in a copy, make one `bug`-tagged item and
  one untagged item; `stage prompt spec` shows the
  `bug` blob for the first and the `not-tags` blob for the second, and the
  `spec.md` text for both; `stage prompt plan` shows the `generate` script's
  line; `stage prompt review` shows "Invoke the code-review skill.";
  `stage prompt implement` shows the request's text; `tcw work lifecycle`
  lists each binding.
- `test_06_pre_and_post_hooks`: an item at `spec` whose `spec.md` lacks the
  heading: `advance` exits 3 and standard error carries the hook's message;
  `advance --dry-run` after adding the heading exits 0 and no `moves.log`
  exists; `advance` then exits 0 and `resources/moves.log` ends with
  `spec -> plan`.
- `test_07_procedure_extended`: `tcw work procedure create-work` contains
  both a sentence of TCW's own `create-work` text and the project's.
- `test_08_tags_and_documentation`: `tcw work tags list` prints the three
  tags; `tcw work docs` prints both entries; `stage prompt implement` shows
  the documentation entries in place of the marker.
- `test_09_hook_limits`: `tcw project config --origin` names
  `work.hooks.timeout` as 60 and `output-cap` as 16384; then, in the copy,
  add `.tcw/hooks/slow.sh` (`sleep 5`) as a `spec.pre` binding, set
  `work.hooks.timeout: 1` in the copy's `.tcw/tcw-config.yaml`, and assert
  `advance` to `spec` exits 3 with "exceeded the 1s timeout" (R9).
- `test_11_environment_override`: with personal configuration on and
  `TCW_USER_NAME__BOOKSHELF="Sam Example"` set, `tcw project config
  --origin` reports `user.name` as Sam Example and names the variable as
  where it came from; `TCW_WORK_HOOKS_TIMEOUT__BOOKSHELF=1` makes
  `project config` exit 1 saying `work.hooks.timeout is a shared key` (R11).

(Corrected at implement: the first draft set the timeout through
`TCW_WORK_HOOKS_TIMEOUT__BOOKSHELF`. An override variable may set only a key
of the allowed list, and `work.hooks.timeout` is a shared key
(`skills/configure/references/personal.md`, the key table), so that variable
stops every command with exit 1. Row 9's test sets the timeout in the copy's
configuration instead, and row 11 uses `user.name`, which is on the allowed
list, and shows the refusal of a shared key as well.)

Done when: these tests pass, and the guard test on `bookshelf` in place
still passes.

### 4. `unary/bookshelf`: work items (R3, R4, R34-R37)

Make each item with `tcw work new "<title>" --tag … [--priority …]
[--effort …] [--complexity …]`, request on stdin, then write each stage's
document or round by hand and move it with `tcw work advance`. Verdict
rounds carry front matter `verdict: accepted` and `judges: <the implement
round judged>` (`tcw/work/layout.py:61-78`).

| Title | Ends at | Contents |
| --- | --- | --- |
| Let members donate books | inbox | `new --stage inbox` |
| Email a reminder before a loan is due | request | tag `feature`; priority high |
| Fix renewals counting the wrong day | spec | tag `bug`; `spec.md` **without** `## Acceptance criteria`, so it cannot move to plan |
| Show a book's shelf on its page | plan | tag `feature`; spec and plan |
| Reserve a book | implement | tag `feature`; priority high, effort medium, complexity high; assignee `Robin Example`; spec, plan, `implement/round-1.md`; a handoff (`tcw work path … implement --handoff`); two comments (`tcw work comment`) |
| Notify a member when a reserved book is back | request | `--parent` the item above, nested in its folder |
| Search by author | review | `--blocked-by` "Reserve a book"; spec, plan, `implement/round-1.md` |
| Renew a loan online | qa | spec, plan, implement round 1, review round 1 `accepted` |
| Borrow a book | completed | spec, plan, implement round 1, review and qa round 1 `accepted`; `capabilities.yaml` with `changed: [bookshelf.capabilities/lending/borrow-a-book]`, written before the move out of implement, where the records gate reads it; `postmortem/postmortem.md` |
| Barcode scanner support | discarded | `tcw work discard … --reason "the library has no scanners"` |

Tests:

- `test_03_items_at_every_stage`: `tcw work list --json` stages, as a set,
  equal {inbox, request, spec, plan, implement, review, qa, completed,
  discarded}; "Borrow a book"'s folder holds `postmortem/postmortem.md`.
- `test_04_item_details`: `tcw work show` of "Reserve a book" prints its
  priority, effort, complexity, assignee and two comments, and lists the
  nested item under `children`; `show` of "Search by author" names it under
  `blocked-by`; `tcw work path … implement --handoff` folder holds a handoff.
- `test_34_built_in_gates`: in a copy, "Renew a loan online" given an
  accepted qa round and with its review round removed refuses `advance` to
  completed (exit 3, "completion gate", naming review); "Reserve a book",
  at implement, given a `capabilities.yaml` naming a missing capability,
  refuses the move out of implement (exit 3, "records gate").
- `test_35_forced_move`: "Fix renewals counting the wrong day", at spec
  with no acceptance criteria, is refused the move to plan (exit 3); with
  `--force --reason "…"` it moves (exit 0, prints `plan`), and `tcw work
  show` prints a comment carrying the reason and naming the hook it went
  past.
- `test_36_discard_and_reopen`: `show` of the discarded item prints its
  reason; `advance <it> --to request` with no reason is refused (exit 3);
  with `--reason "…"` it reopens (exit 0).
- `test_37_rename_and_move`: in each component, a rename and a move, each
  exit 0, then `list` shows the new paths and `validate` passes:
  `tcw taxonomy rename shelf bookcase`, `tcw taxonomy move loan/due-date
  --top`, `tcw capabilities rename lending/fines late-fines`, `tcw
  capabilities move catalogue/print-labels --into lending`, `tcw work rename
  <id-path> search-by-author-or-title`, and `tcw work move <id-path> --top`
  on the nested item, which keeps its `parent`.

(Corrected at implement: an item at qa has no qa round to remove, so the
completion gate is shown by an accepted qa round over a missing review
round. `capabilities move` takes `--into <folder>` or `--top`, not a
destination path, and row 37 asks for both a rename and a move in each
component, which the first draft did not test. A `capabilities.yaml` holds
no `tcw-version` line, and an item without one passes the records gate, so
only the completed item carries one.)

Confirm each command's exact form with its `--help` before writing the
test.

Done when: these pass, and the guard test on `bookshelf` in place passes
with no warning.

### 5. `unary`: personal template and READMEs (R10, D5)

- `examples/unary/bookshelf/personal-config.example.yaml`: `tcw-version`,
  `user.name: Robin Example`, and a personal `work.stages.implement.prompt`
  of `inherit: true` plus a `blob:`. A comment at its top says to copy it to
  `.tcw/tcw-config.local.yaml`.
- `examples/unary/README.md`: what the setup is (UC-1), one short section
  per row of R1-R12 and R33-R37 naming the file to open, with a fenced
  block of commands to try that starts `cd examples/unary/bookshelf`, the
  note that writing commands change checked-in files (copy first, or `git
  checkout -- examples/` after), and that `tcw serve` shows the project in
  a browser.

(Corrected at implement: the first draft asked for a table. A table cell
cannot hold a code block, and C12 asks that every command follow a `cd` in
the same code block, so each row has a short section instead. The note
that only tags are inherited is left to the setups that have parents.)
- `test_10_personal_configuration`: in a copy, remove
  `TCW_NO_PERSONAL_CONFIG`, copy the template to
  `.tcw/tcw-config.local.yaml`; `tcw work edit <item> --assign-me` then
  `show` prints `Robin Example`, and `stage prompt implement` shows the
  personal blob.

Done when: these pass, and `test_readme_commands_run_in_a_project` passes on
the new README.

### 6. `simple-inheritance` (R13-R22)

```sh
mkdir -p examples/simple-inheritance/{recipes,recipes-mobile}
(cd examples/simple-inheritance/recipes && tcw project new --id recipes)
(cd examples/simple-inheritance/recipes-mobile && tcw project new --id recipes-mobile)
```

`recipes` (the parent):

- tags `feature`, `bug`.
- taxonomy: `recipe` (Recipe), `ingredient` (Ingredient), `step` (Step),
  feature `cooking` (`--vocab recipe --vocab ingredient --vocab step`).
- capabilities: `recipes/view-a-recipe` (Supported),
  `recipes/add-a-recipe` (Supported), `recipes/scale-a-recipe` (Partial,
  Gaps "only whole-number servings"), `recipes/share-a-recipe` (Missing).
  `recipes/add-a-recipe` gets `prependedDocs: [resources/before-you-start.md]`
  by hand, with that file in its `resources/` (R17).
- one completed item, "Print a recipe", with review and qa accepted.

`recipes-mobile` (the child):

- `parents: [recipes]`; tags `- inherit: true` and `offline` (R19);
  `stages.qa.enabled: false` (R22).
- `tcw capabilities set recipes/add-a-recipe --status Partial --field
  "Gaps=no photo editing yet"` writes the override (R15), then by hand
  `appendedDocs: [resources/camera.md]` with `camera.md` reading "…or take
  a photo of the dish with the camera." (R17).
- `tcw capabilities set recipes/view-a-recipe --field Priority=P1`: an
  override listing neither document list, which keeps the parent's (R17).
- taxonomy override: `tcw taxonomy set recipe --label "Recipe card"` (or
  the `add` form `--help` gives) (R16).
- own capability `mobile/cook-offline` (Supported).
- one completed item, "Save recipes for offline use", with only a review
  round `accepted` (R22).

Tests (on copies of `simple-inheritance`): add both to `PROJECTS`, and
`test_13` to `test_22` as the spec's Coverage table names them:

- `test_13_parent_found_next_door`: `tcw project info` in the child names
  `recipes` with its folder; copying `recipes-mobile` alone and running
  `validate` reports the parent unresolved and exits 0.
- `test_14_inherited_records`: `capabilities list --scope up` includes
  `recipes.capabilities/recipes/share-a-recipe`.
- `test_15_capability_override`: `show recipes/add-a-recipe` prints
  `overrides: recipes.capabilities/recipes/add-a-recipe` and `Status:
  Partial`.
- `test_16_taxonomy_override`: `taxonomy show recipe` prints the label
  "Recipe card" and an `overrides:` line.
- `test_17_attached_documents`: `show recipes/add-a-recipe` in the child
  prints the parent's prepended text, then the description, then "take a
  photo", in that order; `show recipes/view-a-recipe` prints the parent's
  description only.
- `test_18_undo_override`: `capabilities reset recipes/add-a-recipe` then
  `show` prints no `overrides:` line and `Status: Supported`; `taxonomy rm`
  of the override then `show recipe` prints "Recipe".
- `test_19_inherited_tags`: `work tags list` prints `feature`, `bug` and
  `offline`.
- `test_20_add_at_inherited_path_refused`: `capabilities add
  recipes/share-a-recipe …` exits 3 and names `set`.
- `test_21_drift`: `capabilities drift` exits 1 and names
  `recipes/scale-a-recipe` and `recipes/share-a-recipe` as unreviewed.
- `test_22_disabled_stage`: `work lifecycle` marks `qa` disabled; the
  completed item has no `qa/` folder.

`examples/simple-inheritance/README.md`: as step 5's, for R13-R22, plus the
note that only `work.tags` and `work.jira` pass down a parent link
(`tcw/config.py:69`), with the stages, hooks and procedures each project's
own.

(Corrected at implement:
- Tags are registered with `tcw work tags add`, not by hand. In a project
  with parents it writes `- inherit: true` itself, so the child's tags list
  came out as the plan asks with no hand edit.
- A taxonomy label is `K=V`, so the override is `tcw taxonomy set recipe
  --label "shown-as=Recipe card"`.
- `project info` names the parent as `recipes (inherit: all)` with no
  folder; `project info --json` gives the folder under `parents[].path`, so
  row 13's test reads it there.
- Row 17: the parent's `recipes/view-a-recipe` listed no documents, so an
  override "keeping the parent's" lists would show nothing. It now lists
  `appendedDocs: [resources/allergies.md]`, and the test checks that the
  child's Priority-only override still shows that text after the
  description.
- Row 18: after `capabilities reset` and `taxonomy rm` the path is no longer
  the child's own, so `show` without `--scope up` exits 4 and says to add
  it. The test shows that, then reads the parent's record with `--scope up`.
- Row 21: `drift` lines are `unreviewed: <full identifier>: …`, so the test
  matches `recipes.capabilities/recipes/scale-a-recipe` and
  `…/share-a-recipe`. The Priority-only override of `view-a-recipe` is also
  listed, since it never set a status.)

Done when: these pass, and the guard test passes in place for both
projects.

### 7. `complex` (R23-R32)

Make the five projects with `tcw project new --id <id>` in
`examples/complex/company`, `examples/complex/libraries/payments`,
`examples/complex/shop`, `examples/complex/shop-web` and
`examples/complex/shop-mobile`.

- `company`: tags `bug`, `feature`, `security`; taxonomy `customer`,
  `order`; capabilities `accounts/sign-in` (Supported) and `checkout/pay`
  (Supported, "Pay for an order").
- `payments`: `parents: [{id: company, inherit: [taxonomy]}]`; its own
  `checkout/pay` (Supported, "Pay by card"), and `payments/refund`
  (Partial, Gaps "no partial refunds"); work item "Support card refunds" at
  implement.
- `shop`: `parents: [company, payments]`; `children: [shop-web,
  shop-mobile]`; `.tcw/tcw-manifest.yaml` placing `payments` at
  `../libraries/payments` (R25); tags `- inherit: true` and `storefront`;
  its own `checkout/pay` (Supported, "Pay at checkout"), the remedy D2.1
  describes (R24); work item "Launch the new storefront" at plan.
- `shop-web`: `parents: [{id: shop, inherit: [taxonomy, capabilities]}]`
  (R27); tags `web`; an override of `accounts/sign-in` setting Priority P0;
  then `tcw project convert-records --to front-matter`, and set its
  `tcw-version` lines to at least 4.3.0 (R30); work item "Build the product
  page" with `--parent shop.work/<the storefront item's folder>` (R29).
- `shop-mobile`: `parents: [shop]`; tags `mobile`; work item "Add Apple and
  Google Pay" with `--blocked-by payments.work/<the refunds item's folder>`
  (R29).

Before writing this step's tests, run `tcw validate` in all five in place.
If any prints a warning that D2.1 does not account for, stop and return to
the spec.

Tests (on copies of `complex`): add all five to `PROJECTS`, and:

- `test_23_three_levels_and_load_order`: `tcw project info` in `shop-web`
  lists the load order `company`, `payments`, `shop`, `shop-web`.
- `test_24_two_parents`: with `shop`'s own `checkout/pay` removed from the
  copy, `validate` in `shop` warns that `company` and `payments` each have
  an object at `checkout/pay`, and `capabilities show checkout/pay --scope
  up` prints "Pay by card" (the last-listed parent's).
- `test_25_manifest`: `project info` in `shop` names `payments` at
  `../libraries/payments`; with the manifest removed, `validate` reports
  `payments` unresolved.
- `test_26_project_variable`: move `libraries/payments` to another folder
  under `tmp_path`, delete the manifest, set `TCW_PROJECT_PAYMENTS` to the
  new folder; `project info` in `shop` names it there.
- `test_27_inherit_per_link`: `work tags list` in `shop-web` prints only
  `web`; `capabilities list --scope up` includes `accounts/sign-in`.
- `test_28_children_and_scope_down`: `capabilities list --scope down` in
  `shop` includes `shop-web.capabilities/accounts/sign-in`; with
  `parents:` removed from `shop-mobile`, `validate` in `shop` reports the
  name-back error.
- `test_29_cross_project_items`: `work show` of the shop-mobile item names
  the payments item under `blocked-by`; `work show` of the shop-web item
  names the shop item as its parent.
- `test_30_front_matter_layout`: `shop-web`'s capability folders hold
  `description.md` with front matter and no `tcw-capability.yaml`;
  `capabilities show accounts/sign-in` prints `Priority: P0`.
- `test_31_change_to_another_project_refused`: in `shop-web`, `tcw
  capabilities rm checkout/pay` (an inherited record) exits 3.
- `test_32_project_commands`: `project list` in `shop` names all five
  projects; `project config --origin` names `company` as the origin of the
  inherited tags.

`examples/complex/README.md`: as step 5's, for R23-R32, including D2.1's
explanation of the two-parents warning and its remedy, and the note that
`capabilities show checkout/pay` in a project that does not own it needs
`--scope up`.

(Corrected at implement:
- `payments` also needs a committed `.tcw/tcw-manifest.yaml`, placing
  `company` at `../../company`. The search tests the folders next to a
  project and each folder above it, never the neighbours of those, so from
  `libraries/payments` it does not reach `complex/company`; without the
  manifest `validate` in `payments` reports `company` unresolved.
- `payments` takes no configuration from `company`, so it has no tags; its
  item is made untagged, with `--priority high`.
- `shop`'s own `checkout/pay` cannot be made by one command: `capabilities
  add` is refused at an inherited path, and `capabilities set` takes no
  `name` field. It is made with `tcw capabilities set checkout/pay --status
  Supported`, then its `name:` and `description.md` are written by hand,
  which makes it the complete object D2.1's warning asks for.
- `shop`'s item at `plan` also has a short `plan.md`, as bookshelf's item at
  plan does.
- `shop-web`'s tags are `- inherit: true` and `web`. `tcw work tags add web`
  wrote only `web`, since the link passes no `config`; but a tags list
  without `inherit: true` takes no parent's tags whatever the link says, so
  row 27's Removal (dropping `inherit:` from the link) would not change the
  tags and its test could not fail. The `inherit: true` line is written by
  hand, so the link's `inherit:` is what keeps `shop`'s tags out.
- `shop-web` also has its own `web/browse` capability, so the front-matter
  layout shows a complete record as well as an override.
- `tcw work new --parent shop.work/…` in `shop-web` makes the item at the top
  of `shop-web`'s work folder: an item is nested only in its own project's
  parent.
- Row 26's test sets `TCW_PROJECT_COMPANY` as well. The moved `payments`
  still carries its own manifest placing `company` at `../../company`,
  relative to its old folder; TCW refuses a manifest entry that disagrees
  with the search, so `company` must be placed too.
- Row 27's test checks `shop.capabilities/checkout/pay`,
  `payments.capabilities/payments/refund` and the override
  `shop-web.capabilities/accounts/sign-in` under `--scope up`. A plain list
  prints an override under its own identifier, so `company`'s
  `accounts/sign-in` is not a line of its own.
- Row 24's test removes the whole `shop/docs/capabilities/checkout/` folder,
  since an empty `checkout/` left behind draws a second warning, and checks
  that D2.1's warning is the only one.
- All five projects validated clean in place before the tests were trusted:
  no warning outside D2.1.)

Done when: these pass, and the guard test passes in place for all eight
projects.

**If this step grows past one review's size**, stop after `company`,
`payments` and `shop`, and propose to the user splitting `shop-web` and
`shop-mobile` into a child item (spec Risks).

### 8. The index and the documentation entry (D5, D6, C10, C12)

- `examples/README.md`: near the top, the warning D5 gives; then one
  paragraph per setup with a link to its README; then the note that only
  tags are inherited, that hooks run no git and why, and a pointer to
  `docs/guide/configuration.md` for the git-committing hook.
- `.tcw/tcw-config.yaml`: add under `work.documentation` the entry D6 gives
  (path `examples/<setup>/README.md`, trigger `Public-API`). Nothing else in
  the file changes.
- Run `tcw validate` at the repository root: still passes.

Done when: `pytest` passes in full (C8), and `git status` after it shows no
change under `examples/` (C6).

### 9. Documentation Sync

The entries from `tcw work docs`, and what this change does about each:

- `docs/changelogs/upcoming/TCW-191-add-example-tcw-projects-under-examples-with-tests-that-run-tcw-against-them.md`
  **[Any-Code-Change]**: fires (a test module and a configuration entry).
  Write it: `## Added` (the `examples/` setups and `tests/test_examples.py`)
  and `## Internal` (the documentation entry in `.tcw/tcw-config.yaml`).
- `README.md` **[Public-API]**: does not fire. Installation and what each
  part is for are unchanged. Pointing the README at the examples is TCW-192.
- `docs/release-notes/upcoming/<folder>.md` **[Public-API]**: does not fire.
  Nothing in the installed `tcw` changes, and the examples are not shipped.
  TCW-192 writes the entry when the guides start pointing readers at them.
- `docs/guide/<topic>.md` **[Guide-Topic-Change]**: does not fire. No
  setting, written file or record changes (TCW-192 edits the guides).
- `skills/<component>/SKILL.md` **[Skill-Driven-Component]**: does not fire.
- `skills/configure/references/<document>.md`
  **[Configuration-Key-Change]**: does not fire. The new documentation
  entry is a value of an existing key, not a new key.
- `docs/use-cases.md` **[Project-Setup-Change]**: does not fire. No setup's
  behavior changes; the examples model existing cases.
- `docs/guide/jira.md` **[Jira-Change]**: does not fire.

Invoke the `documentation-sync` skill at this step to confirm the list.

### 10. File the gap the review found

File the `capabilities add --status Partial` gap (spec Notes) as its own
item with the `work-create` skill, tagged `capabilities` and `bug`, naming
TCW-191 as its origin. It does not block this item.

## Verification

What the tests cannot check:

- **Criterion 3's removals.** At review, for each row with a **Removal**
  entry in the spec's Coverage table, make that edit in the working tree,
  run that row's test, see it fail, and restore the file (`git checkout --
  examples/`). The reviewer reads why each failed.
- **Reading the READMEs as a reader would** (QA plan scenarios 1-2): every
  file a README names exists and shows what the README says.
- **A fresh clone** (C4): `git clone` the branch into a scratch folder,
  `pip install -e .` there in its own virtual environment, and run the eight
  `tcw -C … validate` commands from its root.
- **No commit from a hook** (QA plan scenario 5): after running the hooks
  scenario in a copy, `git log -1` in the checkout is unchanged.
- **The public-repository rule**: grep the diff for real names, keys and
  paths (`git diff main --stat` and a read of every new file's names).
