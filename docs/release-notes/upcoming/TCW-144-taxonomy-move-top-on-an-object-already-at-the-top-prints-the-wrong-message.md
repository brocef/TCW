## Fixes

- Moving a term, capability or work item to the place it is already in, with
  `--top` or `--into`, now says that it is already there and that nothing was
  changed. It used to say the object "already has that name", which read as if
  you had asked for a rename. The command is still refused, with the same exit
  code, and still writes nothing.
