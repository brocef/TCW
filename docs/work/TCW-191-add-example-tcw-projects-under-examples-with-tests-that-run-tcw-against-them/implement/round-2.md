# Implement round 2

Answers `review/round-1.md` (rejected). All changes are in `c222d570`.

## What was done, by the review's numbered list

1. **`test_31`** now also asserts the refusal's message,
   "shop.capabilities/checkout/pay belongs to project 'shop'".
2. **`test_02`** matches the `parent: bookshelf.capabilities/lending/borrow-a-book`
   line itself, and every field as a `Field: ` line (`Gaps`, `Blocked by`,
   `Superseded by` with their values, and `Subject` to `When` on
   `borrow-a-book`).
3. **`test_20`** asserts "'recipes-mobile' already inherits" and
   "tcw capabilities set recipes/share-a-recipe".
4. **`test_13` and `test_25`** assert "0 errors, 0 warnings, 1 unresolved"
   and "project 'recipes' is not on this machine" (or `'payments'`).
5. **Row 34's README section** gives three commands a reader runs in place:
   the plain dry run ("qa has no usable verdict"), `--to completed
   --dry-run` (the completion check's own "qa is none, not accepted"), and
   "Reserve a book"'s dry run, which the records check lets through. It then
   says how to see the records check refuse in a copy: a `capabilities.yaml`
   whose `new:` names a missing capability by its full identifier. That
   recipe was tried in a copy and gives "records gate: … declared new but
   not in the ledger", exit 3.
6. **The changelog entry** says `tcw://` links.
7. **`examples/complex/README.md`, row 24,** describes the warning instead of
   quoting it.
8. **README accuracy:** row 3-4 says "at least one item at each stage", with
   two at request; the `--handoff` command is said to print the path of the
   next handoff; row 8 says bookshelf's documentation entries name the
   library system's own `README.md` and `docs/changelog.md`, which the
   example leaves out and TCW does not require; row 26 says its command
   prints the same as plain `project info`, and how to see the variable
   matter in a copy.

**The review's separate-change findings.** The rename noise is already
`tcw.work/TCW-137-the-rename-mention-list-matches-ordinary-words-for-a-one-part-name`
(at request); a comment there now records that row 37's README reaches it.
The TCW-194 validate error is left to that item's session.

## Tests

Watched go red, in a throwaway worktree with the new test file:
removing renew's `parent:` line fails `test_02` at the `parent:` assertion,
which the old test did not; removing `recipes-mobile`'s `parents:` fails
`test_20`; removing `shop-web`'s `parents:` fails `test_31`. The message
assertions are exact strings from the current output.

Bare `pytest -q` from the repository root at `c222d570`, run just now:
**9094 passed, 115 skipped**. `git status --short examples/` afterwards:
empty.

## What the plan or spec got wrong

Nothing new. The review's findings were defects in the tests and READMEs,
not in the plan or the spec.

## Records changed

None; `capabilities.yaml` still declares nothing.

## Rejections answered

`review/round-1.md`, every item under "What implement must do".
