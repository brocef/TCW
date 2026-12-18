## Added

- `tcw work show` of one of the active project's items, under the default scope, prints `note: blocks and children count only the items of '<id>'; --scope down adds its child projects: …` on standard error when the project declares children (TCW-160). The names come from the project registry the command has already opened (`FsProjectRegistry.declared_child_ids`); no child's items are read. Standard output and the `--json` document are unchanged.
