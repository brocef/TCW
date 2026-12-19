## Fixed

- `tcw migrate` stops when the manifest of a related project that is already migrated places a project that yours needs at the wrong folder, and names the entry to correct. Until now it could convert from the wrong project's files.
