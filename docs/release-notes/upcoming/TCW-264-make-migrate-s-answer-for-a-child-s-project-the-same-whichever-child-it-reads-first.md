## Fixes

- With two copies of a project in one family, the order in which the projects are listed decides in fewer cases whether `tcw migrate` stops. It now stops in cases where it wrote a result that TCW 4 refuses, and goes through in cases where it stopped without need. Run `tcw validate` after the migration, as before: it reports the cases that remain.
