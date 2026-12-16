## Writing the record

TCW's own guidance on how to word one capability. A project can add to it or
replace it under `capabilities.procedures.create`.

- **Choose its place by product surface.** The path's first part is the area of
  the product a user would look in (`billing/`, `auth/`), and a capability
  belonging under another goes inside it with `--parent`. Look at the paths the
  ledger already uses (`tcw capabilities list`) before starting a new one.
- **Name something a user can do.** The name is the ability, in the user's
  words, not the code that provides it.
- **Describe it from the user's side.** The description says what a user can do
  and what they get, starting "As a user, I …" (or "As a user or agent, I …"),
  and covers the whole capability, not only the part a change touched. When
  changing a record, rewrite the description so it is still true of the whole.
- **Link the taxonomy.** When the capability describes behavior around a
  registered taxonomy Feature, set `Feature=<feature-ref>` in addition to any
  useful `Subject=<taxonomy-ref>`.
- **Cross-reference in prose with `tcw://` links.** A description may link to
  another object by its address,
  `[text](tcw://<project-id>.capabilities/<path>)` (or `.taxonomy` and `.work`
  in place of `.capabilities`), in this project or in any other project TCW can
  find. These links add to the structured `Subject` and `Feature` pointers and
  do not replace them; `tcw validate` resolves them and the `tcw serve` viewer
  makes them clickable.
