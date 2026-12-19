## Fixes

- `tcw migrate` now also reads the projects further up, behind the upstream projects of your upstream projects. Before, `tcw validate` could warn about the load order once everything was migrated, and ask you to reorder the parents of a project that `tcw migrate` had just converted.
- `tcw migrate` could write a wrong reference between taxonomy terms when the term belongs to a project that one of your upstream projects extends. `tcw validate` reports such a reference. If `tcw migrate` now stops and says that a term is in more than one project, name the project in the reference: TCW 3 refused that reference too.
