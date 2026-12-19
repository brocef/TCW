## Fixes

- A parent with `inherit: none` no longer causes a warning about the order of parents. If you had that warning, your project may now inherit a different value where two parents set the same key: the one your parents' order asks for.
