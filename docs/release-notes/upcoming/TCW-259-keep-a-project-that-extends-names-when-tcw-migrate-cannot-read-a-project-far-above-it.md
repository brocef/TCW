## Fixes

- `tcw migrate` could leave out a project that yours extends, without a word. It could happen when your project, or one above it, had an `upstream` entry for a project with a parent or an upstream of its own. If you migrated such a project, compare the `parents:` in its `.tcw/tcw-config.yaml` with the `extends` entries it had, and add one that is missing, unless another parent already passes it on.
