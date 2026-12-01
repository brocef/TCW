# Plan — A move to where an object already is says so

The spec is `../spec/spec.md`. Three steps of code and tests, then the records
and documentation. The suite passes after each step except Step 1, whose new
tests are meant to fail until Step 2.

The change is in TCW's own code (`tcw/move.py`), so the item is driven by hand
while it is made (this repository's `CLAUDE.md`, "do not drive the lifecycle
with the `tcw` CLI while TCW's own code is being changed").

## Step 1 — Write the failing tests first

**Changes:** `tests/test_tree_move.py`, `tests/work/test_move.py`.

1. In `tests/test_tree_move.py`, after
   `test_a_rename_onto_a_case_variant_names_the_folder_as_spelled`, add
   `test_a_move_to_where_the_object_already_is_says_so(tcw, taxonomy, argv, said)`,
   parametrized over these rows (the `taxonomy` fixture already holds the
   term `invoice`, the term `invoice/refund`, and the capabilities `cli` and
   `cli/x`):

   | `argv`                                                                  | `said`                                                                                   |
   | ----------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
   | `["taxonomy", "move", "invoice", "--top"]`                              | `demo.taxonomy/invoice is already at the top of the store; nothing was changed`          |
   | `["taxonomy", "move", "invoice", "--top", "--json"]`                    | the same                                                                                 |
   | `["taxonomy", "move", "invoice/refund", "--into", "invoice"]`           | `demo.taxonomy/invoice/refund is already in invoice; nothing was changed`                |
   | `["taxonomy", "move", "invoice/refund", "--into", "demo.taxonomy/invoice"]` | the same                                                                             |
   | `["capabilities", "move", "cli", "--top"]`                              | `demo.capabilities/cli is already at the top of the store; nothing was changed`          |
   | `["capabilities", "move", "cli/x", "--into", "cli"]`                    | `demo.capabilities/cli/x is already in cli; nothing was changed`                         |

   Each row: take `snapshot(taxonomy)`, run the command, and assert
   `result.code == 3`, `said in result.err`,
   `"already has that name" not in result.err`, and that the snapshot is
   unchanged.

2. In the same file, after `test_ac17_an_override_is_not_moved`, add
   `test_an_override_already_at_the_top_says_it_is_already_there(tcw, inherited)`:
   write an override of `core.capabilities/cli` with
   `obj(app, "capabilities", "cli", Status="Stable")`, take the snapshot, run
   `["capabilities", "move", "cli", "--top"]`, and assert exit 3,
   `app.capabilities/cli is already at the top of the store; nothing was changed`
   in standard error, and the snapshot unchanged.

3. In `tests/work/test_move.py`, after
   `test_rename_to_the_same_name_is_refused`, add
   `test_a_move_to_where_the_item_already_is_says_so(tcw, demo, argv, said)`,
   parametrized over:

   | `argv`                                          | `said`                                                                         |
   | ----------------------------------------------- | ------------------------------------------------------------------------------ |
   | `["work", "move", R, "--top"]`                  | `f"demo.work/{R} is already at the top of the store; nothing was changed"`     |
   | `["work", "move", f"{EPIC}/{P}", "--into", EPIC]` | `f"demo.work/{EPIC}/{P} is already in {EPIC}; nothing was changed"`          |

   with the same four assertions as item 1 (using this file's `snapshot`).

**Done when:** `pytest tests/test_tree_move.py tests/work/test_move.py` shows
exactly these new cases failing (9 of them), each because the message is still
`already has that name`, and every other test passing.

## Step 2 — Give the move path its own message

**Changes:** `tcw/move.py`, in `_moved_to` only.

- Import nothing new: `Refused` is already imported (`tcw/move.py:28`).
- Replace

  ```python
      if top:
          return last
  ```

  with

  ```python
      if top:
          if last == old:
              raise Refused(f"{target.full_id} is already at the top of the store; "
                            f"nothing was changed")
          return last
  ```

- Replace the last line, `return f"{joined}/{last}"`, with

  ```python
      new = f"{joined}/{last}"
      if new == old:
          raise Refused(f"{target.full_id} is already in {joined}; nothing was changed")
      return new
  ```

  This sits after the walk down the destination, so a destination that is not
  allowed is still refused as before (exit 2); the folder an object is
  already in always passes that walk.
- Add to `_moved_to`'s docstring: "A destination equal to the object's place
  is refused (exit 3) here, in words that say so; check c's 'already has that
  name' is left to a rename."

`_check_free` is not changed.

An advisor consulted at implement corrected where the check must go: on the
move path only and before `_check_free`, never inside it, because `rename`
shares `_check_free` and its words must stay. `_moved_to` is called by
`move_object` only when `new_name is None`, and before `_check_free`, so this
step already meets that; it was kept as written.

**Done when:** the Step 1 tests pass, and the full suite passes when run as CI
runs it (bare `pytest`, from the repository's root). In particular
`test_rename_to_the_same_name_is_refused` (`tests/work/test_move.py`) still
passes, which proves the rename words are kept.

## Step 3 — Record the capability changes

**Changes:** the three `description.md` files declared in `capabilities.yaml`:

- `docs/capabilities/taxonomy/rename-or-move-a-term/description.md`
- `docs/capabilities/capabilities/rename-or-move-a-capability/description.md`
- `docs/capabilities/work/move-a-work-item/description.md`

Add to each, at the end of its first paragraph, one sentence: "A move to the
place it is already in is refused, saying it is already there and that nothing
was changed." (with "it" read as the term, capability or item). Change no
status or other field.

**Done when:** `tcw validate` reports 0 errors (run it with the code from
Step 2 in place; it reads files and does not drive the lifecycle).

## Documentation Sync

Evaluated against every entry `tcw work docs` prints:

| Entry | Fires? | What to do |
| --- | --- | --- |
| `docs/changelogs/upcoming/<folder>.md` [Any-Code-Change] | Yes | Create `docs/changelogs/upcoming/TCW-144-taxonomy-move-top-on-an-object-already-at-the-top-prints-the-wrong-message.md` with a `## Fixed` entry: `move_object`'s `_moved_to` refuses a `--top` or `--into` destination equal to the object's place with `<full id> is already at the top of the store; nothing was changed` or `<full id> is already in <id-path>; nothing was changed` (exit 3, unchanged); before, check c's rename wording `already has that name` was printed. Covers `tcw taxonomy move`, `tcw capabilities move` and `tcw work move`, overrides included. |
| `docs/release-notes/upcoming/<folder>.md` [Public-API] | Yes | Create `docs/release-notes/upcoming/TCW-144-taxonomy-move-top-on-an-object-already-at-the-top-prints-the-wrong-message.md` with a `## Fixes` entry in plain words: moving a term, capability or work item to the place it is already in (with `--top` or `--into`) now says it is already there and that nothing was changed, instead of saying it "already has that name". |
| `README.md` [Public-API] | No | It describes what `move` does, not its refusal messages (`README.md:388`, `455`, `653`); nothing there is now wrong. |
| `docs/guide/<topic>.md` [Guide-Topic-Change] | No | `docs/guide/taxonomy-and-capabilities.md` ("Renaming and moving") and `docs/guide/work.md` describe moves without quoting this refusal. |
| `docs/guide/jira.md` [Jira-Change] | No | Nothing a command does to a ticket changes; a no-op move made no Jira call before and makes none now. |
| `skills/<component>/SKILL.md` [Skill-Driven-Component] | No | The `taxonomy`, `capabilities` and `work` skills name the commands and their rules, none of which change; they do not quote this message. |
| `skills/configure/references/<document>.md` [Configuration-Key-Change] | No | No configuration key changes. |
| `docs/use-cases.md` [Project-Setup-Change] | No | No setup behaves differently beyond the message (spec, Use cases). |

Invoke the `documentation-sync` skill at the end to confirm this table.

## Verification

Beyond the tests, rerun the spec's reproduction with the changed code, in a
fresh scratch project outside the repository (`tcw project new --id demo`, a
term `widget` with `widget/part`, capabilities `toplevel` and `auth/login`,
one work item; and a `core`/`app` pair where `app` overrides `core`'s term and
capability `shared`):

- `tcw taxonomy move widget --top` prints
  `tcw taxonomy move: demo.taxonomy/widget is already at the top of the store; nothing was changed`
  and exits 3;
- `tcw taxonomy move widget/part --into widget` prints
  `... demo.taxonomy/widget/part is already in widget; nothing was changed`;
- the same for `tcw capabilities move` and `tcw work move`, and for the
  overrides in `app`;
- `tcw taxonomy rename widget widget` still prints `already has that name`;
- `git status` in the scratch project shows no change after the commands.

The tests cannot show that the wording reads well to a person; the qa stage
judges that from this run's output.

## Coverage of the acceptance criteria

| Criterion | Step |
| --- | --- |
| 1, 2 (taxonomy `--top`, `--into`, full identifier) | Step 1 item 1, Step 2 |
| 3 (capabilities and work) | Step 1 items 1 and 3, Step 2 |
| 4 (`--json`) | Step 1 item 1, Step 2 |
| 5 (override) | Step 1 item 2, Step 2 |
| 6 (rename words kept) | Step 2's "Done when" |
| 7 (real moves unchanged) | Step 2's "Done when" (full suite) |
