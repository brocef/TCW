---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed by a separate read-only `tcw:reviewer` agent that did not write the
code. The dispatching session checked its test findings against
`tests/test_examples.py` and wrote this round.

**Suite.** Bare `pytest -q` from the repository root at `c5533da4`:
`9094 passed, 115 skipped in 1001.70s`. `git status --short examples/`
afterwards: empty.

**Documentation entries.** The reviewer had no `documentation-sync` skill
and checked `tcw work docs` by hand. The changelog entry and the examples'
READMEs fire and are written; no other entry fires. The changelog's wording
needs one fix (finding 6).

## Criteria

- **C1 met.** Eight project folders named after their IDs, four READMEs, and
  no `.tcw/` outside the eight projects.
- **C2 not met for row 34.** The README's command for row 34
  (`examples/unary/README.md:243-246`) exits 3 with "qa has no usable
  verdict", which is neither the completion gate nor the records gate the
  row is about. Every other README command was run (reading commands in
  place, writing commands in a copy) and does what the README says.
- **C3 not met for row 31.** All 28 rows with a Removal entry fail for the
  right reason when their edit is made, including rows 18 and 20, which were
  not tried at implement. But row 31 is `n/a`, so its test must assert the
  refusal's message as well as its exit code, and `test_31`
  (`tests/test_examples.py:959-964`) asserts only exit 3.
- **C4 met.** A fresh clone, with `env -i`, a scratch home and no `TCW_*`
  variable: all eight `tcw -C <path> validate` exit 0 with "0 errors, 0
  warnings, 0 unresolved".
- **C5 met.** No hook script runs git; every `command:` binding is
  `sh .tcw/hooks/…`.
- **C6 met.** No change under `examples/` after the suite.
- **C7 met.** IDs are unique and none is `tcw`.
- **C8 met.** The suite passes, and `examples/` is in no exclusion list.
- **C9 met.** All 64 `tcw-version` lines are 4.3.0, matching `__version__`.
- **C10 met.** The change touches only `examples/`, `tests/test_examples.py`,
  one line of `tests/test_repo_lifecycle.py`, the changelog entry, the item's
  folder, and the one documentation entry in `.tcw/tcw-config.yaml`.
- **C11 met.** The three `file:` bindings are under `.tcw/prompts/`.
- **C12 met.** The README guard test passes, and `examples/README.md` carries
  D5's warning.

`capabilities.yaml` declares nothing, which is right: no TCW capability
changed.

## What implement must do

1. `test_31`: also assert the refusal's message ("belongs to project
   'shop'").
2. `test_02` (`tests/test_examples.py:288`): the parent check can never
   fail, because the parent's identifier is a prefix of renew's own
   identifier, which `show` prints. Removing renew's `parent:` line leaves
   the test green. Match the `parent:` line itself, and match the other
   fields there (lines 287-297) as `Field:` lines rather than bare words.
3. `test_20` (`:761`): `"set" in err` matches too much; assert the message
   names `tcw capabilities set`.
4. `test_13` (`:660`) and `test_25` (`:863`): "unresolved" is in every
   validate summary, even "0 unresolved", and "recipes" matches
   "recipes-mobile". Assert one unresolved project, by name.
5. Row 34's README command: give one a reader can run that shows a
   built-in gate.
6. The changelog entry says "`tcw.link` entries"; the term is `tcw://`
   links.
7. `examples/complex/README.md:91-93` quotes validate's warning word for
   word, which the spec's non-goals leave to TCW-192 and no test keeps
   true.
8. README accuracy: `unary/README.md:96` (`--handoff` prints the path to
   write a new handoff to); `:80` ("one item at each stage", but two are at
   request); `complex/README.md:148` (the `TCW_PROJECT_PAYMENTS` command
   points where the manifest already does, so nothing visible changes);
   bookshelf's own documentation entry names a `README.md` bookshelf does
   not have.

## Needs a separate change

- `tcw taxonomy rename shelf bookcase`, which `unary/README.md:277` suggests,
  prints about 20 "not rewritten" lines triggered by the plain word "shelf"
  in prose. That is TCW's rename behavior; the example can avoid it by
  renaming a less common word, but the noise itself belongs to its own item.
- `tcw validate` at the repository root reports TCW-194's `design.md`
  outside its `resources/`. It predates this item and belongs to the
  TCW-194 session; it will block this item's move to `completed`.
