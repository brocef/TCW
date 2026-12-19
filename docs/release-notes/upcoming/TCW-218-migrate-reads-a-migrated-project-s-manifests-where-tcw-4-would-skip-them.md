## Fixed

- `tcw migrate` stops when a parent or child that is already migrated names other projects and has a damaged manifest, and names the file. Until now it could read another copy of a project than TCW 4 uses afterwards.
