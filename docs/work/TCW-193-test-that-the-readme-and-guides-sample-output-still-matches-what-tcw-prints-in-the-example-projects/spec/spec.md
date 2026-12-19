# Spec — Test that the README and guides' sample output still matches what tcw prints in the example projects

## Capability changes

None. Only a test, two documented samples and the description of the samples change.

## Problem

TCW-192 marked the samples that were run in the projects under `examples/`, and wrote down how. Nothing runs them again, so they drift when a command's output changes. `tests/test_doc_samples.py` checks only their form.

Of the 32 marked samples, run again on 2026-12-19 at commit 9d1e5ffab, two no longer hold:

- `README.md:394` leaves out the `next:` line that `tcw work advance` prints.
- `docs/guide/taxonomy-and-capabilities.md:622` is cut with `[...]`, though the rules in `examples/README.md` say that nothing is shortened.

The others differ only in the day and time of the run, and in spaces at the end of a line.

## Goals

1. Each marked sample is a test that runs its commands as `examples/README.md` says, and fails when the output differs from the sample.
2. A failure names the document and the line, and shows the difference, so that the sample can be corrected from it.
3. The two samples above show what `tcw` prints.

## Non-goals

- Samples with no marker. They are not recorded runs.
- A command that rewrites the samples. The failure shows the lines to paste.
- Windows. The samples are run with `sh`, and were recorded on macOS. The test is skipped there.

## Design

- The reading of marked blocks is shared by the check of their form and the new test.
- A fresh copy of the setup is made with `copy_setup` in `tests/test_examples.py`, under `<folder>/examples/<setup>`. The commands run in one `sh`, which prints each command line before running it, with both output streams in one pipe, no standard input, `TCW_NO_PERSONAL_CONFIG=1` and no other `TCW_` variable. `tcw` is a small script that runs the `tcw` under test.
- Before comparing, three things are made equal on both sides: the folder of the copy becomes `<clone>`, spaces at the end of a line are dropped, and a date or time that no file of the setup holds becomes `<day>` or `<time>`. Such a date can only come from the run. A date that the setup holds is compared as it stands.

## Abstraction litmus test

No operation is added or changed.

## Use cases

None changes. The samples show UC-1 (`unary`), and several related projects (`simple-inheritance`, `complex`).

## Acceptance criteria

1. Every marked sample has a test of its own, named by document and line, and all pass.
2. Changing a word of a sample, leaving out a line, or adding one fails that sample's test, and the message shows the line.
3. The tests pass whatever the day they run on.
4. A changed date that the setup holds fails the test.
5. A sample that reads its input, or that moves a project, runs as documented.

## Risks

- A change to a command's output now also needs a change to the documents. That is the purpose.
- About 30 seconds of computing time are added to the suite, spread over its workers.
