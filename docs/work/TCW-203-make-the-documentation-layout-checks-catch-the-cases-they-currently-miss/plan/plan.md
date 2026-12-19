# Plan — Make the documentation layout checks catch the cases they currently miss

1. **The folder map.** Tests for criterion 1, then `map_patterns`. _Proof:_ they fail before.
2. **The bindings.** The fixed list and its test. _Proof:_ remove one binding and its sentence in a copy, and read the failure.
3. **The old prefixes.** A test that `MOVED` matches both, then the pattern. _Proof:_ the whole check lists each live line that names one, and each is either mended or excused with its reason.
4. **The padding.** `prettier --write` on the two files changed nothing, so nothing is left to do.

## Documentation

No entry fires: nothing that runs outside the tests changes, and the padding adds no fact.

## Verification

The changed test files on Python 3.12 and 3.14, and the full suite with the batch.
