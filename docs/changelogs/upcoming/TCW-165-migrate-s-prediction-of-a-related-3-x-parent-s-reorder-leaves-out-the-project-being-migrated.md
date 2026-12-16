## Fixed

- `tcw migrate`: when it predicts that a related 3.x project's own migration
  will reorder that project's parents, it now checks that prediction the way
  that migration will check it, with the project being migrated included.
  `_Converter._keep_every_order` records each related project's reorder
  (its parents as converted and as reordered); reorders recorded inside a
  trial conversion of `_below_graphs` are forgotten with the trial. Once the
  active project's links are known, `_Converter.recheck` asks, for each
  recorded reorder, `_fails_in_own_run`: it reads the family from the related
  project's own folder (`read_family`, walked in full), makes a new
  `_Converter` over it with the active project's final links put in when
  that walk places it, and each of the related project's parents as its own
  run will write it (`_Converter._written`: a migrated one from its file, a
  3.x one converted over its own family, its own parents first), and
  compares the load order of every project below with the list as converted
  and as reordered. The active family's predictions are not touched.
  `plan_links` converts in rounds (`_convert_settled`), withholding each
  reorder that fails and converting again with a new `_Converter`, until a
  round withholds nothing; the loop is bounded by the related 3.x projects
  plus one and raises a `RuntimeError` past that. The settled round's links
  of the active project stay in `family.predicted` until `plan_links`
  returns, so finding the projects below no longer converts the active
  project again. A run that withholds nothing gives the same output and
  writes the same files as before, except where `Family`'s placement reaches
  a migrated member below the active project only after the conversion: that
  member now sees the active project's converted parents (including one
  added by `capabilities.extends`), which can raise a B20 that was not raised
  before.
