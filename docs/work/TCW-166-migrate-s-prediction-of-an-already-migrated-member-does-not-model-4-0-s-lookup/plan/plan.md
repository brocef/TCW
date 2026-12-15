# Plan — Migrate's prediction of an already-migrated member does not model 4.0's lookup

Spec: [`../spec/spec.md`](../spec/spec.md).

Order with other items: none required. TCW-171 edits `_declares_a_project`,
which Step 2's moved rule calls; TCW-165 edits `tcw/migrate/config.py`.
Whichever lands second rebases, and its review covers the combined change.

## Step 1 — Failing tests

New file `tests/migrate/test_migrate_family_lookup.py` (module docstring:
TCW-166, migrate placing an already-migrated member's relatives as TCW 4
does):

- `test_an_entry_only_in_a_migrated_members_ancestors_manifest` — the
  spec's reproduction 1, built with `tests.projectfiles.write_config` and
  `write_manifest`; `read_family(a, "a", mapping).member("x", "t", "f")`
  returns a member whose `folder` is `far/x`, and `family.blockers == []`
  (criterion 1).
- `test_a_relative_entry_read_from_a_linked_worktree` — reproduction 2,
  with the `git`, `_commit_all` and `_linked` helpers of
  `tests/test_manifest_worktree.py`; placed at `code/x`, no blocker
  (criterion 2).
- `test_a_relative_entry_naming_a_repository_is_read_as_written` —
  criterion 3: as reproduction 2, with `m`'s entry
  `{"path": "../../x", "repository": URL}` and a repository at
  `elsewhere/x` with `URL` as its `origin` holding a 4.0 `x`; placed at
  `elsewhere/x`. Before writing it, confirm with
  `FsProjectRegistry.open(elsewhere/w/m).project_folder("x", ...)` that TCW 4
  gives `elsewhere/x` in that fixture; if it does not, fix the fixture, not
  the expectation.
- `test_m6_writes_an_entry_a_migrated_ancestors_manifest_would_overrule` —
  reproduction 3 through `tcw migrate --no-jira` (the `migrate` helper of
  `tests/migrate/test_migrate_extends.py`): the written manifest has
  `x: ../x`, no `A12` in the output, and `tcw project path x` in `a` exits 0
  printing `ws/x` (criterion 4).
- `test_m6_still_leaves_an_entry_out_when_nothing_overrules_the_search` —
  criterion 5: the same without `m`'s manifest; no
  `.tcw/tcw-manifest.yaml` is written.
- `test_conflicting_copies_across_read_orders_block` — criterion 5a,
  parametrized over the read orders the fixture can produce (`g` read before
  `c`, and `c` before `g`; drive the order by which parent or child `a`'s
  configuration names first, or by calling `member` for each in turn before
  asking for `x`): each order records the same B20, and `x` is not placed.
  A second case with both entries at `far/x`: no blocker, placed at `far/x`.
  Before writing the expectation, confirm with TCW 4 itself
  (`FsProjectRegistry.open(ws/m).project_folder("x", ws/m)` after reading
  the family in each order) that its answer really does differ between the
  orders in this fixture; if it does not, change the fixture until it does.
- `test_an_answer_is_kept_once_given` — criterion 5b.

Run on `main`: the first, second, fourth and the conflicting-copies test
fail (B5 / A12 / no B20), the fifth passes; the third may fail or pass on `main` depending on whether the
read-as-written check changes the answer there — record which.

## Step 2 — One rule for an entry's folder, shared

`tcw/store/project.py`:

- Add module-level `entry_config_path(source_config: Path, written: str,
  url: str | None, anchors: tuple[Path, Path] | None) -> Path`, holding the
  bodies of `_locator_path` (`:1451-1481`) and `_worktree_copy`
  (`:1483-1513`) with `self._anchors` replaced by `anchors`; split the
  second into `worktree_copy(resolved, anchors)`.
- `_locator_path` and `_worktree_copy` become one-line calls to them with
  `self._anchors` (keep the methods: `_worktree_copy` has other callers,
  `:1657`, `:2191`, `:2213`).

Done when: the full suite passes unchanged, `tests/test_manifest_worktree.py`
and `tests/test_project_lookup.py` in particular.

## Step 3 — `manifest_entries_4` uses it

`tcw/migrate/family.py:226-243`: add a parameter
`anchors: tuple[Path, Path] | None`, and resolve each entry with
`root_of(entry_config_path(Path(folder) / SENTINEL, entry.path, entry.url,
anchors))` instead of the plain join at `:239-241` (keep `expanduser`, which
the registry applies in `_entry_answer`, `:2215`). Callers:
`_edges` (`:283`) passes the `anchors` it receives;
`tcw/migrate/config.py:1373` passes `worktree_anchors(root)` (the active
project's own).

Done when: Step 1's worktree tests (criteria 2, 3) pass and the suite passes.

## Step 4 — `_edges` reads the manifests TCW 4 reads, in its order

`tcw/migrate/family.py`:

- `Family` gains `entries_for(project_id, member, anchors)`, returning the
  folder and `how` for `project_id` named by the 4.0 `member`, by the
  spec's Design 2 order, which copies TCW 4's `_family`
  (`tcw/store/project.py:2039-2071`) and `_below` (`:2105-2120`):
  `member`'s entries; then the 4.0 ancestors of `member` read so far, in the
  reverse of `member`'s load order (`tcw.store.base.load_order_of` over the
  parent links of the members read so far; on a loop, the reached set as
  `_reached_up` gives it); then the 4.0 members read so far from which
  parent links lead up to `member`, fewest links first, ties in read order
  (keep a read-order list on `Family`, appended when a member is read);
  then `search_4`; then, if the search found nothing, the in-passing
  manifests: the members the entries of the first three steps place,
  breadth first, each read once. If the ordering code can be shared with
  TCW 4's rather than copied (a module-level function taking the links and
  the read order), share it, as Step 2 does for the path rule.
- Cache each answer in `Family` by `(project_id, member ID)` for the run,
  and return the cached one on a second call, as TCW 4's `_locate` does
  (`:2122-2127`).
- The read-order check (spec Design 2): when steps 2-3 decided, look at the
  entries for `project_id` in every other step-2 or step-3 manifest among
  the members placed so far; if one names a different folder (compare with
  `_identity`-style device and inode, so two spellings of one folder do not
  count) that holds `project_id` in either form, record blocker `B20` with
  the spec's wording and return None. Add `B20` wherever migrate lists its
  blocker codes (`grep -rn '"B19"' tcw/migrate docs`), including the
  migration guide's table if it has one.
- `_edges` (`:268-296`) becomes a method call to it for each named project
  (it needs the family; make `_edges` take `family` or move it onto
  `Family` — `_walk_to` is its only caller, `:188`).
- Keep "absent at `member.folder.parent / project_id`" when nothing places
  it, and "absent at the entry's folder" when an entry decides but its
  folder holds neither form, as today (`:285-295`).

Done when: criterion 1's test passes, and the suite passes; especially
`tests/migrate/` (placement feeds every conversion).

## Step 5 — M6 asks what TCW 4 would read first

`tcw/migrate/config.py`:

- `Links` (where `plan_links` fills `ancestors` and `below`, `:1068-1071`)
  gains `order: tuple[str, ...]`, set to `order.ids` at `:1064`.
- `plan_manifests(root, located, project_id)` (`:549-561`) takes `family`
  and the `Links`; `tcw/migrate/plan.py:494-495` passes them.
- `_plan_entry` (`:563-589`): compute once per run
  `earlier = {pid for each 4.0 member of family.read whose ID is in
  links.order or links.below, other than the active project, whose
  manifest_entries_4(folder, anchors) has an entry}`; at both places that
  return early because the search finds the folder (`:582-585`, `:587-589`),
  return early only when `pid` has no entry in any of them.

Done when: criteria 4 and 5's tests pass, and the full suite passes with bare
`pytest`.

## Step 6 — Documentation Sync

Invoke the `documentation-sync` skill. Entries expected to fire:

- `docs/changelogs/upcoming/TCW-166-migrate-s-prediction-of-an-already-migrated-member-does-not-model-4-0-s-lookup.md`
  (Any-Code-Change): `## Fixed` (placement order, the worktree rule, M6) and
  `## Internal` (`entry_config_path` and `worktree_copy` moved to module
  level).
- `docs/release-notes/upcoming/TCW-166-migrate-s-prediction-of-an-already-migrated-member-does-not-model-4-0-s-lookup.md`
  (Public-API): `tcw migrate` no longer reports a related project missing
  when TCW 4 would find it through another project's manifest or from a
  worktree, and keeps a manifest entry that another project's manifest
  would otherwise overrule.
- `docs/upgrading/migration-guide-3.X-to-4.0.0.md` (Guide-Topic-Change): if
  it describes M6 or how a related project is located during a migration
  (`grep -n "M6\|search" docs/upgrading/migration-guide-3.X-to-4.0.0.md`),
  add that an entry is written when a parent's manifest would decide
  otherwise.
- Not expected to fire: README, CONTRIBUTING, skills, configure references,
  examples, use cases (no setup's behavior changes beyond matching TCW 4).

## Verification

Run the QA plan's first scenario against the built `tcw`. The placement
changes are internal and covered by the tests.
