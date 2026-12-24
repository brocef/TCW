## Added

- `vocabulary` and `relatesTo` in each term of `tcw taxonomy list --json` and `tcw taxonomy search --json`, as full identifiers, equal to those of `tcw taxonomy show --json`. `GET /api/taxonomy` of the web app has them too, beside its `relates_to`. The schema number stays 2.
- `/tcw-browse [work|taxonomy|capabilities]` in the mod's pane (`hooks/mod/browse.tsx`, with the content worked out in `lists.ts`), and pages for a term and a capability (`record.tsx`). Terms and capabilities are read with `list --scope up --json` when first opened (`records.ts`); after exit code 7, a missing parent, the plain command follows. A link or parent that names an overridden term is matched by its path.
- Suggestions for the arguments of TCW's skills and commands, at the event `prompt.autocomplete` (`suggest.ts`). They come from the list of items the mod already keeps, sorted by `byPriority` of `lists.ts`.
- `tests/test_mod_stages.py`: the mod's stages and priorities equal those of `tcw/work/model.py`.

## Changed

- The mod's list of items also keeps each item's `priority` and `tags`.
- The setting `interface` covers the lists and the suggestions, and its description names them.
- Where no item was mentioned, `/tcw-work-item` names `/tcw-browse`.

## Internal

- `changed.ts` tells the pane that a list changed, and `stayOnEntry` in `browse.tsx` then keeps the keyboard on its entry. An entry's key holds its place in the list, and a field's key the time at which its list was opened. `goToField` puts the keyboard in the field when a list is opened, whatever the pane showed before.
- `turns.ts` holds the rule for reads that must not overlap, `tools.tsx` the pane's shared buttons.
