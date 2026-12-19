# Implement round 1 — Test that the README and guides' sample output still matches what tcw prints in the example projects

## What was done

On the branch `fix/TCW-193`.

- `tests/test_doc_samples.py` runs each of the 32 marked samples again in a fresh copy of its example, and fails with a diff when the output differs.
- The samples at `README.md:394` and `docs/guide/taxonomy-and-capabilities.md:622` show what `tcw` prints.
- `examples/README.md` says that the suite runs the samples, and how to correct one.

## Test result

11,445 tests pass and 201 are skipped on Python 3.14 and on 3.12, on the four items merged together (TCW-193, TCW-205, TCW-137, TCW-264).

## What the plan or the spec got wrong

Nothing.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- A day or time that no file of the example holds is not compared, since the run writes it.
- The samples are not run on Windows. They are run with `sh`, and were recorded on macOS.
