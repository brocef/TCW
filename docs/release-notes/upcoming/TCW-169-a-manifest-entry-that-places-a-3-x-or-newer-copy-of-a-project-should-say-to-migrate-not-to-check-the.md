## Fixes

- When a related project is still on TCW 3.x, or was written by a newer TCW,
  and the only manifest that says where it is belongs to another project, TCW
  now says so, naming the folder and telling you to run `tcw migrate` in it or
  to upgrade TCW. Before, it said no project with that ID was known and to
  check the spelling.
