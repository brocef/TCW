## Fixes

- On Windows, removing a taxonomy term or a capability whose folder holds a
  read-only file now removes it, as on macOS and Linux, instead of stopping
  partway. The same goes for the files `tcw migrate` and
  `tcw project convert-records` delete, and for the empty work folder
  `tcw project new` moves elsewhere, and a project fetched onto an empty
  read-only folder now takes its place. A file another program has open is
  still left in place and named.
