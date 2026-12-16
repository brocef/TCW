## Fixed

- `tcw migrate` now places the related projects an already-migrated (4.0)
  member names where TCW 4's lookup will look for them, asked from that
  member: its own manifests, then the manifests of its 4.0 ancestors in the
  reverse of its load order, then those of the 4.0 projects below it,
  then the search, then the manifests reached in passing, over the
  projects read so far (`Family._answer`, after `FsProjectRegistry._answer`).
  A migrated member's 4.0 parents are read in the order listed, each with
  its own parents before the next, as TCW 4's walk up reads them
  (`Family._climb`), a parent read earlier by another reading included,
  and each answer is kept for the run. In the manifests reached in passing,
  every entry of both manifests is followed, and only into a folder holding
  a 4.0 project, as `FsProjectRegistry._located_by` follows them. Before,
  only the member's own manifests and the search were read, so a project
  placed only by an ancestor's manifest was reported missing (B5).
- A migrated member's manifest entries are now resolved by TCW 4's rule
  for a linked worktree (`entry_config_path`), and its personal manifest is
  read where TCW 4 reads it (`personal_file`): a relative entry leading out
  of the worktree is read beside the main checkout, so migrating from a
  linked worktree no longer reports such a project missing.
- M6 now writes the active project's manifest entry for a related project
  when a manifest of one of its 4.0 ancestors, or of a 4.0 project below it
  (`Links.consulted`), places that project at another folder than the one
  the search finds. Before, the entry was left out, TCW 4 then refused the
  disagreement, and the run's own check reported it as A12.
- New blocker B20: when two manifests TCW 4 could read before its search
  (a migrated member's ancestors' and lower projects') place a project at
  two different folders that each hold it, which one TCW 4 uses depends on
  the order it reads the family in, so the run stops and asks for an entry
  in the member's own manifest. A reading that finds the project already
  placed as such a conflict records B20 again if it is no longer among the
  blockers (a caller that set them back), so the project is never left
  unplaced with nothing said.

## Internal

- `FsProjectRegistry._locator_path` and `_worktree_copy` are now thin
  wrappers over the module-level `entry_config_path` and `worktree_copy` in
  `tcw/store/project.py`, and the order of `_family` is the module-level
  `family_order` and `projects_below` (the old `_below` method), so
  `tcw migrate` shares them. `manifest_layers_4` gives the two manifests'
  entries one mapping per manifest, and `manifest_entries_4`, now those
  merged, takes the active project's worktree anchors; `plan_manifests`
  takes the family and the new `Links.consulted`.
