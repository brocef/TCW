# Implement round 2

Answers review round 1 (rejected). Written by hand: `tcw/` was under change
again, so the lifecycle was worked without the `tcw` CLI from the move back
to implement onwards.

## Steps done

Each fix began with a test that was run before the fix and failed for the
reason the finding gives. The two parts of a fix that no failing test covered
first, the `resources/` exception in F1 and the line shift in F3, were broken
on purpose afterwards and their tests went red.

- **F1, `rm` deleting a child record with broken front matter.**
  `tcw/object_folders.py` `removal_blockers` takes `layout`; under
  `front-matter` it counts every `description.md` below the folder outside a
  `resources/` folder, whatever its front matter holds. `tcw/store/fs.py`
  passes the store's layout through `_blocked_removal` and the removal
  target check. Tests in `tests/test_record_layout_move.py`: `rm` of a term
  and of a capability refuses with exit 3 while a child holds front matter
  without `tcw-version`, no front matter, or front matter that does not parse
  (6 cases, each deleted the child before the fix), and a `description.md` in
  `resources/` still does not block (broken on purpose: red).
- **F2, a folder's own description refused when converting to state-file.**
  `tcw/convert_records.py` `_record`: under `state-file`, a `description.md`
  with no state file beside it and no record's front matter is a folder's
  own description and is skipped. Tests in `tests/test_convert_records.py`:
  with and without `--to state-file` the run now says there is nothing to
  convert; towards `front-matter` the refusal names Design 5.3's "this folder
  is not a record" and no version (this half already held).
- **F3, line numbers outside `tcw validate`.** The shift validate used moved
  to `tcw/front_matter.py` `on_file_lines`, and `read_record` applies it to
  every front-matter YAML error, so the store, `rename` and `move` name the
  file's line. `read_record`'s default loader now names the file, which
  `rename` had reported as `<unicode string>`. Tests in
  `tests/test_record_layout_read.py` for `list`, `show`, `rm` and `rename`.
- **F4, a parent reporting its child's problem.** `tcw/store/fs.py`
  `_View.unreadable_problem` matches only the object's own folder or one of
  its record files. Test in `tests/test_record_layout_read.py`.
- **F5** is narrowed, as the review round says: a front-matter record whose
  YAML does not parse is already in the target layout and is reported by
  every command, so converting to `front-matter` leaves it alone.

## Tests

Bare `pytest` from the checkout root, as CI runs it, on 2026-12-02 over every
change in this round: `8726 passed, 115 skipped in 1268.23s (0:21:08)`, exit 0.
`tcw validate` on this repository: 0 errors.

## What the plan or spec got wrong

- **Spec 3.4** said the removal guard counts a `description.md` "whose front
  matter holds a `tcw-version` key". Under `front-matter` that let `rm`
  delete a child record whose front matter was broken. Corrected in the spec,
  marked as corrected at review round 1.

## Records changed

- `capabilities/remove-a-capability`, `taxonomy/remove-a-local-term`: under
  `front-matter`, every `description.md` below the folder outside
  `resources/` counts as a state file, whatever its front matter holds.
- `cli/keep-a-records-fields-as-front-matter`: the blank line comes before
  the description only when there is one.

## Documentation entries

`documentation-sync` over this round's change: `docs/changelogs/upcoming/`
[Any-Code-Change] fired (the removal guard and the line numbers);
`docs/guide/taxonomy-and-capabilities.md` [Guide-Topic-Change] fired for the
blank-line wording. No CLI surface, configuration key, skill-facing behaviour
or use case changed, so no other entry fired; the release note already
describes the behaviour as it now is.
