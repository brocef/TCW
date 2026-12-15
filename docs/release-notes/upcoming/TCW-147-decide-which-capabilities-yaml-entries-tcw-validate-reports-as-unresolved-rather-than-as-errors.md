## Fixes

- `tcw validate` no longer fails just because a work item's
  `capabilities.yaml` names a capability or term in a project that is not on
  this machine, such as a sibling repository a CI job did not clone. It now
  lists that entry as unresolved, as it already does for other references
  into a missing project, and exits 0 when nothing else is wrong. The same
  goes for a project whose records are kept in a repository not fetched here,
  and for one whose records inherit from a project that is not here. The
  entry must still be checked before the item can move on from
  implementation. Entries that are wrong for a reason on this machine, such
  as naming a project that keeps no capabilities, still fail.
  `tcw validate --remote` reports them the same way.
- When a project's own capabilities or taxonomy are kept in a repository
  not fetched to this machine, `tcw validate` now says so for entries naming
  that project, instead of saying the project keeps none.
