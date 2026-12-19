## Fixes

- `tcw migrate` no longer stops for a project that is "not on this machine" when another related project says where it is.
- The order of a project's children in its configuration decides less often whether `tcw migrate` stops because two manifests place a project in two folders.
