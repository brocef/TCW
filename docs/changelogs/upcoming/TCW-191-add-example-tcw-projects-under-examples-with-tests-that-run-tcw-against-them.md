## Added

- `examples/`: three example setups of TCW projects, each with a README that
  names what it shows, the file to open and a command to try, and an index in
  `examples/README.md`:
  - `unary/bookshelf`, one project on its own: taxonomy, capabilities and
    `tcw.link` entries, work items at every stage, stage prompt bindings
    (including `file:` and `when: {tags: …}`), a `pre` and a `post` hook,
    procedures, tags, documentation entries, hook limits, a personal
    configuration template, and the built-in gates, forced moves, discarding,
    reopening, renaming and moving.
  - `simple-inheritance/{recipes,recipes-mobile}`, a parent and one child:
    inherited records and tags, capability and taxonomy overrides,
    `prependedDocs` and `appendedDocs`, undoing an override, drift, and a
    stage turned off in the child.
  - `complex/{company,libraries/payments,shop,shop-web,shop-mobile}`, five
    projects: three levels of parents and the load order, two parents
    defining one path, manifests and `TCW_PROJECT_<ID>`, `inherit:` per
    parent link, `children:` and `--scope down`, cross-project `blocked-by`
    and parent items, the front-matter record layout, and the project
    commands.
- `tests/test_examples.py`: one test per feature row, run on copies of the
  setups under `tmp_path`, plus guard tests run in place: every project
  validates with no error or warning, project IDs are unique and none is
  `tcw`, no hook script runs git, every `tcw` command in a README runs in a
  project folder, prompt files live under `.tcw/prompts/`, and every
  `tcw-version` is a 4.x no newer than the package's.

## Internal

- `.tcw/tcw-config.yaml`: a `work.documentation` entry for
  `examples/<setup>/README.md` (trigger `Public-API`), so a change to a
  command or behavior an example lists prompts an update to its README.
