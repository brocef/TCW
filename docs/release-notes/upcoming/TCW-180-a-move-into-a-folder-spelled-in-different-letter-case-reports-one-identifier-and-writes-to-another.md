## Fixes

- Moving a term, capability or work item `--into` a folder typed with
  different capital letters from the folder that exists (such as `auth` for
  `Auth`) is now refused, writes nothing, and says how the folder is spelled.
  Before, on a Mac or Windows machine the command printed a name that did not
  match where the record went, and could rewrite links to that wrong name; on
  Linux it made a second folder differing only in capital letters.
- `tcw work move` given a work item's old path, after the item was moved
  elsewhere, now says the item is not there (exit 4) instead of claiming it
  is "already at the top" or that its folder "already exists".
- Moving something `--into` a path where a file of that name already exists
  is now refused before anything changes. Before, it could rewrite links to
  the moved item and then fail, leaving them pointing nowhere.
