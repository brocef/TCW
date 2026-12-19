## Fixes

- `tcw migrate` no longer stops for a project that is "not on this machine" when the project itself does not say where it is, and one of its parents or children, or one of theirs, does.
- The order of a project's children in its configuration decides less often whether `tcw migrate` stops because two manifests place a project in two folders.
