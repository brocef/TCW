# Plan — Read the projects above an upstream project when migrate predicts a load order

1. Measure main on random families whose links pass something. The families of TCW-165 pass nothing, which has had no part in a load order since TCW-164.
2. `_walk_above` and `Family.above` in `tcw/migrate/family.py`, with tests for each rule of the design.
3. The reproduction as a test, in both orders.
4. Compare with main: predictions, written files, output.
5. The comment in `_classify` that names this item, the changelog, the release note.
