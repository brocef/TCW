# Plan — Check tcw:// links written in Markdown's other forms

Built on the branch of TCW-14, and merged after it. The tests pass after each step.

## Steps

1. **The forms, with tests that fail first.** New `tests/test_link_forms.py`: the list of criterion 1, each form once with a missing and once with an existing address, through `tcw validate`; criteria 2, 3 and 7. New `tcw/links.py`: the patterns of the spec's table and one function that gives, for a text, each link's address with its start and end, and the end of the whole link, in the order of the file. `tcw/validate.py`: `links_outside_code` uses it and leaves out what lies in code; `_LINK_RE` goes.
   _Proof:_ the new tests pass, and `tests/test_validate.py`, `tests/test_validate_command.py` and `tests/test_known_missing_links.py` pass unchanged.
2. **The mark.** `tcw/validate.py`: `known_missing_marks` compares with the end of the whole link, and knows which links are definitions, after which no mark counts. `tests/test_known_missing_links.py`: the case "a link with a title" moves from the wrong marks to the right ones; angle brackets, spaces, `<tcw://…>` and a link by reference are added (criterion 6).
   _Proof:_ those tests.
3. **The rename.** `tcw/rewrite.py`: `rewrite_links` takes the new result; nothing else changes, since it replaces the address by its position. `tests/test_link_forms.py` gets criterion 4, each form through `tcw taxonomy rename`.
   _Proof:_ those tests, and the existing tests of renames and moves.
4. **The migration.** `tcw/migrate/legacy.py`: `links_3x` uses `tcw/links.py` on its text without code, with the positions it keeps already; `_LINK_RE_3X` goes, and its comment is rewritten. A test beside the one for `TCW://` (TCW-220) in `tests/migrate/` for criterion 5.
   _Proof:_ all of `tests/migrate`.

The riskiest is step 1's pattern for a definition: too wide, it reads ordinary text as a link and gives an error where there was none. Criterion 3 and this repository's own documents (criterion 8) are the check.

## Documentation

- `docs/guide/linking-and-validation.md` [Guide-Topic-Change]: which forms are checked, and which a mark can follow. The sentence that a link with a title is not checked goes.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change]: one file each, named by the item's folder. The release note says that a run may show new errors, and what to do about them.
- The records `cli/reference-a-tcw-object`, `cli/validate-a-project` and `cli/mark-a-link-as-known-to-be-missing`. The last is declared in `capabilities.yaml` once TCW-14 is merged, since it does not exist on `main` before.
- `docs/development/use-cases.md` [Project-Setup-Change] does not fire: no setup behaves differently.

## Verification

- The QA plan by hand, with the page in `tcw serve` for scenario 6.
- `tcw validate` in this repository and in each project under `examples/`.
