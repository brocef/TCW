## Fixes

- In a family of projects that is partway through moving to TCW 4, the load
  order `tcw migrate` reports for a project (its D8 line, and what it says the
  project will inherit) now takes into account the project being migrated,
  and each related project's own migration as that migration will see the
  family from its own folder. So it matches the order TCW 4 uses, once the
  rest of the family is migrated parents first, in more families than
  before. Before, it could assume that a parent still on TCW 3 would have its
  list of parents reordered by its own migration, when that migration leaves
  the list as it is because reordering it would change the load order of the
  project just migrated; or that the parent would keep its list, when its
  own migration, which does not see every project this one sees, in fact
  reorders it. Some families are still
  reported wrongly, as before, so run `tcw validate` once the whole family
  is migrated to see the order TCW 4 actually uses.
