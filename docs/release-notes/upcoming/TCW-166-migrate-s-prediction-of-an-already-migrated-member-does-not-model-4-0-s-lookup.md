## Fixes

- `tcw migrate` no longer stops saying a related project is not on this
  machine when TCW 4 would find it: through the manifest of a project above
  or below an already-migrated relative, or, when you migrate from a linked
  git worktree, through a manifest entry that leads out of the worktree.
- `tcw migrate` now keeps a project's manifest entry for a related project
  when an already-migrated parent's manifest places that project somewhere
  else. Before, it left the entry out, and TCW 4 then refused to say which
  folder to use (the run listed it under "needs attention").
- When two already-migrated projects' manifests place the same related
  project in two different folders, each holding a copy of it, `tcw migrate`
  now stops with blocker B20 instead of picking one: which one TCW 4 would
  use depends on the order it happens to read them. Add an entry for the
  project to the manifest the message names, and run `tcw migrate` again.
