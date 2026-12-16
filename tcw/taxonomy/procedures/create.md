## Writing the term

TCW's own guidance on how to word one taxonomy term. A project can add to it or
replace it under `taxonomy.procedures.create`.

- **One entry per distinct concept or feature.** A near-synonym or a merely
  related concept is a `relatesTo` link (in the term's fields, written as the
  other term's full identifier), not a second term.
- **Skip generic framework nouns** (Controller, Service, Request) unless they
  carry domain meaning in this project.
- **Nest specializations** under the term they specialize, with `--parent`.
- **Keep descriptions short:** one or two sentences of what the noun means here.
- **Labels for distinctions readers filter on.** Use a label for a distinction
  the project already makes and readers need to filter on, such as product
  terms versus internal technical ones. Follow the keys and values the project
  already uses (`tcw taxonomy list --json` shows them) rather than inventing
  new ones, and do not put in a label what belongs in the description.
- **Cross-reference in prose with `tcw://` links.** A description may link to
  another object by its address, `[text](tcw://<project-id>.taxonomy/<path>)`
  (or `.capabilities` and `.work` in place of `.taxonomy`), in this project or
  in any other project TCW can find. `tcw validate` resolves those links and
  the `tcw serve` viewer makes them clickable.
