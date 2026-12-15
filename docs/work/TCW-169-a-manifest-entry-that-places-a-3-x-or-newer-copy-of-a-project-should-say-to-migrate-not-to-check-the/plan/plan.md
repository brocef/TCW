# Plan — A manifest entry that places a 3.x or newer copy of a project should say to migrate, not to check the spelling

Spec: [`../spec/spec.md`](../spec/spec.md).

Order with other items: none required. TCW-171 also edits `_entry_answer`
and `_probe_text`; landing it first is preferred, and the second to land
rebases (spec, "Dependencies").

## Step 1 — Failing tests

In `tests/test_manifest_cousins.py`, after
`test_a_3x_copy_the_search_finds_is_not_overruled_in_passing`, add a helper
`passing_layout(tmp_path)` building the spec's Reproduction (`app`, `sib`
placed by `app`'s manifest with no link between them, `sib`'s manifest
placing `lib` at `../x/lib`), and:

- `test_a_3x_copy_reached_in_passing_says_to_migrate` — `x/lib` holds only
  `tcw-config.yaml` with `id: lib`; `project_folder("lib", app)` raises
  `ProjectGraphError` whose text equals criterion 1's (build the expected
  string from `LEGACY_PROJECT` and the resolved paths, as
  `test_an_entry_placing_a_3x_project_says_so` in
  `tests/test_project_lookup.py` does).
- `test_a_newer_copy_reached_in_passing_says_to_upgrade` — criterion 2.
- `test_a_3x_copy_of_another_project_reached_in_passing_is_passed_over` —
  criterion 3: `UnknownProject`.
- `test_a_copy_reached_in_passing_comes_before_a_folder_not_here` — both
  halves of criterion 4, with a second sibling `sib0` placed by `app`'s
  manifest before `sib`.
- `test_the_search_decides_over_a_copy_reached_in_passing` — criterion 5,
  asserting `registry.check() == []`.
- `test_project_path_reports_a_copy_reached_in_passing` — criterion 6, through
  the `tcw` command (`Family.run` or the `tcw` helper of
  `tests/test_manifest_worktree.py`): exit 1, the message on standard error,
  no `check the spelling`.
- `test_a_copy_reached_in_passing_is_not_recorded_for_a_plain_lookup` —
  criterion 8, unit form: `project_folder("lib", app)` raises
  `ProjectGraphError`, then `registry.check() == []`.
- `test_validate_runs_to_the_end_with_an_unused_copy_reached_in_passing` —
  criterion 8, through `tcw validate` in `app` with a note-producing setup
  (find one in `tests/test_validate*.py` that asserts a note is printed, and
  reuse it), and a store setting that makes the store-overlap check look up
  `lib` if one exists; assert exit 0 and the note on standard error. Passes
  before (the entry is dropped today); it guards against recording.
- `test_a_parent_link_reports_a_copy_reached_in_passing` — criterion 9:
  `app` names `lib` as a parent; `registry.check()` contains criterion 1's
  message.

Run them on `main`: criteria 1, 2, 4 (first half), 6 and 9 fail with
`UnknownProject` / "check the spelling"; 3, 4 (second half) and 5 pass
already and guard what must not change.

Done when: the failures are the ones listed, for that reason.

## Step 2 — `_entry_answer` says when it found a copy of the entry's project

`tcw/store/project.py`:

- `_Answer` (`:619-649`): add `copy: str | None = None`, with a comment: the
  kind of copy (`"legacy"` or `"version"`) of the entry's own project that
  the entry's folder holds, which this TCW cannot read; and
  `link_problem: tuple | None = None`, the unrecorded (path, message) pair a
  graph link records (spec Design 4).
- `_entry_answer` (`:2205-2269`): where it builds `wrong` for
  `probe.kind in ("version", "legacy")`, note
  `copy = probe.kind if probe.id == entry.id else None`, and pass `copy=copy`
  into each `_Answer` returned after that point (the `version`/`unreadable`
  return at `:2252-2256` and the final return at `:2257-2258`).

Done when: the suite is unchanged (nothing reads the field yet).

## Step 3 — The in-passing loop keeps a copy as a fallback

`tcw/store/project.py`, `_answer`, the block at `:2142-2167`:

- Beside `not_here = None`, keep `copy = None` (the entry and its `base`).
- In the loop, after the `answer.folder is not None` return: if
  `answer.copy is not None and copy is None`, remember `(entries[project_id], base)`.
- After the loop: if `copy` is set, build the answer from
  `self._entry_answer(entry, base, record=False)` and return it with
  `owner=base`, `problem=f"{entry.file}: {raw}"` (the rendered text, so
  `project_folder`'s message matches criterion 1), `deferred=None`, and
  `link_problem=(entry.file, raw)`, where `raw` is the unrecorded message.
  Nothing is recorded here (spec Design 3). Else return `not_here` as today.
- `_follow` (`:1167-1189`): on the `answer.problem is not None` branch, after
  `self._settle(answer)`, record `answer.link_problem` with `self._problem`
  when it is set (spec Design 4). Check that `_locate`'s answer cache
  (`self._answers`) does not make a second `_follow` of the same link record
  it twice; `_problem` may already drop duplicates — confirm, or guard.
- Update the block's comment: the first entry that finds the folder decides;
  failing that, the first that places a copy of the project this TCW cannot
  read, whose message says what to do; failing that, the first that names a
  folder not on this machine.
- Update `_located_by`'s docstring (`:2062-2075`), which says an entry
  naming a wrong folder is passed over, to add that an entry placing an
  unreadable copy of its own project is the exception.

Done when: every Step 1 test passes, and the full suite passes with bare
`pytest`, and `grep -n "record=True\|_entry_answer(entry, base)" tcw/store/project.py`
shows no recording call added to the in-passing block.

## Step 4 — Documentation Sync

Invoke the `documentation-sync` skill. Entries expected to fire:

- `docs/changelogs/upcoming/TCW-169-a-manifest-entry-that-places-a-3-x-or-newer-copy-of-a-project-should-say-to-migrate-not-to-check-the.md`
  (Any-Code-Change): `## Fixed`, naming `_answer`'s fallback and `_Answer.copy`.
- `docs/release-notes/upcoming/TCW-169-a-manifest-entry-that-places-a-3-x-or-newer-copy-of-a-project-should-say-to-migrate-not-to-check-the.md`
  (Public-API): when a related project is still on TCW 3.x, or on a newer
  TCW, and only another project's manifest says where it is, TCW now says to
  migrate it or to upgrade, instead of to check the spelling.
- The capability record
  `docs/capabilities/cli/find-a-projects-folder-from-its-id/description.md`
  (the "A project not found at all" paragraph), per `capabilities.yaml`.
- `docs/development/use-cases.md` (Project-Setup-Change): S-9's first
  requirement holds for entries read in passing now; check that no known gap
  names this case (none does today).
- Not expected to fire: README, CONTRIBUTING, guides (no guide describes the
  in-passing step; confirm with `grep -rn "in passing" docs/guide`), skills,
  configure references, examples.

## Verification

Run the QA plan's five scenarios against the built `tcw` in throwaway
folders. Nothing in this change is beyond the tests.
