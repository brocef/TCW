## Fixed

- Two command samples show what `tcw` prints: the one in `README.md` that moves an item to its next stage lacked the `next:` line, and the one in `docs/guide/taxonomy-and-capabilities.md` that removes an overridden capability was cut short (TCW-193).

## Internal

- `tests/test_doc_samples.py` runs every command sample marked `<!-- tcw-example: … -->` again, in a fresh copy of its example, and fails with a diff when the output differs. Dates and times that the run wrote are not compared. Not run on Windows (TCW-193).
