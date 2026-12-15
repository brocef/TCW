## Fixed

- `tcw migrate`: when it predicts that a related 3.x project's own migration
  will reorder that project's parents, the check that the reorder changes no
  load order below it now includes the project being migrated and any project
  whose conversion was in progress. `_Converter._keep_every_order` records each
  related project's reorder; the new `_Converter.recheck` compares, once the
  active project's links are known, each recorded pair against every project
  below it; and `plan_links` converts in rounds (`_convert_settled`), withholding
  each reorder that fails and converting again with a new `_Converter`, until a
  round withholds nothing. The loop is bounded by the related 3.x projects
  plus one and raises a `RuntimeError` past that. A run that withholds nothing
  gives the same output as before.
