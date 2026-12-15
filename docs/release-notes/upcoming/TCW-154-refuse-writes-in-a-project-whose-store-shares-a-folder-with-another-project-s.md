## Fixes

- When one project is set up to keep its records in another project's folder,
  or inside or around it, TCW now refuses to add, change or delete records
  there, in either project, instead of quietly changing the other project's
  records. The message names both projects and the folder, and says which
  project's setting to change. Commands that only read still work, and
  `tcw validate` reports the problem as before.
