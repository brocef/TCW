## Fixes

- Several warnings and errors that named a project wrote it with a doubled
  quote, as in `nothing from 'cc''s` or `showing only 'app''s own
  declarations`. They now read naturally, for example `nothing from 'cc'` and
  `showing only the declarations of project 'app' itself`. The messages
  affected are the warning about two unrelated projects with an object at one
  path, the warning shown when a parent project is not on this machine, the
  refusal of `show --project` for another project's object, and several
  `tcw migrate` messages. If a script of yours matches the old text of one of
  these lines, it will need the new text.
