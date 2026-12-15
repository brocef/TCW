## Fixes

- In a family of projects that is partway through moving to TCW 4, the load
  order `tcw migrate` reports for a project (its D8 line, and what it says the
  project will inherit) is now the one TCW 4 uses once the rest of the family
  is migrated. Before, it could assume that a parent still on TCW 3 would have
  its list of parents reordered by its own migration, when that migration
  leaves the list as it is because reordering it would change the load order
  of the project just migrated.
