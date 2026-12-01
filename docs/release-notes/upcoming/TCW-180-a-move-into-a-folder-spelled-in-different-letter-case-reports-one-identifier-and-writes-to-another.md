## Fixes

- Moving a term, capability or work item `--into` a folder typed with
  different capital letters from the folder that exists (such as `auth` for
  `Auth`) is now refused, writes nothing, and says how the folder is spelled.
  Before, on a Mac or Windows machine the command printed a name that did not
  match where the record went, and could rewrite links to that wrong name; on
  Linux it made a second folder differing only in capital letters.
