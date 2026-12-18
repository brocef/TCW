## Fixed

- Web app: Back and Forward across a change of scope or project filter do what the scope control does (TCW-249). `blocker` and the code that adopts an address from history (`shownPath`) compared only the path, so a form stayed open over an item read again under another scope, its unsaved text was not asked about, and its next save was refused as stale. Both now compare the scope too (`scopeOf`, `shownScope`).
- Web app: a save that answers after the scope changed reads the item or entry shown and its lists again, under the scope now shown (`lateWorkAnswer`, `save`). It read them only when the scope was still the one it started in, so the page could keep the value from before the save. This replaces a rule of TCW-245 D2, whose reason ended with TCW-246.
