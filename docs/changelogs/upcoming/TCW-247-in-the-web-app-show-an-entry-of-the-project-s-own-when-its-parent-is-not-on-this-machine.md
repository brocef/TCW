## Fixed

- Web app: the page of one of the project's own taxonomy entries or capabilities opens when a parent it inherits from is missing (TCW-247). `get_term_detail` and `get_capability_detail` fall back to the entry's own declaration, marked `partial`, with a revision over its own files (`_read_for_detail`), where they raised and the server answered 503. The answer carries the reason as `unavailable`, which the page shows.
- Such an entry can be edited. `update_term` checks a Feature's vocabulary on the project's own declaration where that decides it, skips the check when the edit changes neither `kind` nor `vocabulary`, and refuses the edit with `InheritedUnavailable` otherwise, also when a vocabulary entry's own kind is the one that is not known (`_require_ref`).
- The server answers 503 `unreachable`, and no longer 500, when the project is here and the repository its taxonomy or capabilities are kept in has not been fetched (`StoreNotProvisioned` in `error_answer`, TCW-247).
