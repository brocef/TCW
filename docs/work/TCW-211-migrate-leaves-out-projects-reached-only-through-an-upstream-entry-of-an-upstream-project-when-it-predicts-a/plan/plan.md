# Plan — Read the projects above an upstream project when migrate predicts a load order

1. Measure main on random families whose links pass something. The families of TCW-165 pass nothing, which has had no part in a load order since TCW-164.
2. `_walk_above` and `Family.above` in `tcw/migrate/family.py`, with tests for each rule of the design.
3. The reproduction as a test, in both orders.
4. After the first review: the safe reorder, references and plain parents, manifest entries, entries for missing folders, A8. After the second: whose term a reference names, projects read while following the parents of a migrated one. After the third: a child's ID in a reference, references with two readings, projects above a child's upstream. After the fourth: a project that a child places first, and two uncertain readings.
5. Compare with main: predictions, written files, output.
6. The comment in `_classify` that names this item, what the migration guide says of D8, the changelog, the release note.
