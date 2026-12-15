## Fixes

- `tcw validate` now reports a term or capability that overrides one your
  project inherits while naming that same inherited object as its parent:
  `parent names the object itself`. Before, such a hand-written override
  passed without a word.
- `tcw taxonomy add` no longer writes such an override: given a `--parent`
  that names the inherited term it would override, it refuses with
  `parent names the term itself` (exit code 2) and writes nothing.
