## Fixes

- If a file is changed after `tcw migrate` stops partway, the next
  `tcw migrate` still refuses and writes nothing, but its advice no longer
  throws the change away. It now says to copy the changed file outside the
  project first, then put back what the migration expects there, run
  `tcw migrate` again, and re-apply the change to the migrated file. Where
  only restoring the whole project can help, it says to copy the whole project
  folder first. `tcw validate` now says when the migration's progress record
  does not match the project, with the same advice.
