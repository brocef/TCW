## Fixes

- `tcw migrate` now also reads the projects further up, behind the upstream projects of your upstream projects. Before, `tcw validate` could warn about the load order once everything was migrated, and ask you to reorder the parents of a project that `tcw migrate` had just converted.
- `tcw migrate` could write a wrong reference between taxonomy terms when the term belongs to a project that one of your upstream projects extends. `tcw validate` reports such a reference. If `tcw migrate` now stops and says that a term is in more than one project, name the project in the reference: TCW 3 refused that reference too.
- `tcw migrate` can now stop at a problem further up that it did not see before: a loop of projects, or a broken manifest, above one of your upstream projects. TCW 4 would stop at it too. The message names the projects or the file.
