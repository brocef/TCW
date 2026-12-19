## Fixed

- `tcw migrate`'s D1 report says that it is not known whether TCW 3 passed a project's terms, where it is above a project migrated earlier. It said that TCW 3 did not, which was false when that project's `taxonomy.extends` had named it: the migrated file is the same either way. `_passed_by_3x` returns both sets (TCW-161).
