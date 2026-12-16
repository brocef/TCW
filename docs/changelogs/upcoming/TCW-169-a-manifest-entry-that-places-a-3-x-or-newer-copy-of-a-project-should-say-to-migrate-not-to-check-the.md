## Fixed

- A manifest entry read only in passing (the manifests of projects the
  family's entries place, `FsProjectRegistry._located_by`) whose folder holds
  a TCW 3.x copy, or a copy whose `tcw-version` this TCW cannot read, of the
  very project the entry names now gives that entry's message, saying to run
  `tcw migrate` in the folder or to upgrade TCW, instead of being passed over
  until the lookup said "check the spelling". `_entry_answer` sets the new
  `_Answer.copy` (`legacy` or `version`) when the probe's ID equals the
  entry's; `_answer`'s in-passing loop keeps the first such answer as a
  fallback after a found folder and before a folder not on this machine. The
  answer is returned unrecorded, so a lookup that is not a graph link
  (`project_folder`, the store-overlap check, a reference) raises
  `ProjectGraphError` without adding to `check()`; `_follow` records it, from
  the new `_Answer.link_problem`, when the lookup is for a parent or child
  link. A copy declaring another ID, and another tool's root file (TCW-171),
  are still passed over. In `tcw validate`, a child link to such a 3.x copy
  is now an error (it was unresolved, exit 0), and a parent link to a
  newer TCW's copy is still unresolved, but now with the upgrade message
  instead of "not on this machine"; an item reference to such a copy now
  gives the migrate message instead of "check the spelling".
