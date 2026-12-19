## Fixes

- `tcw migrate` could leave out a project that yours extends, without a word, when yours was migrated before its parents. If you migrated a project in that order, compare the `parents:` in its `.tcw/tcw-config.yaml` with the `extends` entries it had.
