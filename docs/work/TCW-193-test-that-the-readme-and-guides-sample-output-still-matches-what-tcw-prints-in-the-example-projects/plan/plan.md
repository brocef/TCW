# Plan — Test that the README and guides' sample output still matches what tcw prints in the example projects

1. In `tests/test_doc_samples.py`, split the reading of marked blocks from the check of their form.
2. Add the test that runs each sample, and tests of the comparison itself: a changed word, a missing line, an extra line, another day, a changed date of the setup.
3. Correct the two samples from what the test prints.
4. `examples/README.md`: say that the suite runs the samples, what it does not compare, and how to correct one. The changelog entry. No release note, since nothing changes for a user.
