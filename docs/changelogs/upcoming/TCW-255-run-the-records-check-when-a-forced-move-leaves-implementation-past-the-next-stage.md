## Fixed

- The records gate runs on every move that takes an item past the implementation, `--force --to qa` and `--force --to completed` included, and not only on the move into the next stage (TCW-255). `gates_for` takes the stage the item comes from, and `passes_records_gate` says which moves count. An item reopened from `discarded` past that line, which needs no `--force`, is now refused when its records are not right.
