# Implement round 2

Answers `review/round-1.md`, which rejected round 1 for three text errors.

- **The quoted finding** begins `… since TCW 2.5.0;`. The guide marks left-out
  words with `…`, as another row of the same tables already did. The whole message
  holds "no longer", which `tests/test_docs_describe_3_0.py` refuses in a guide.
- **"Connected project"** is gone from the capability. Underscores around the words
  had hidden it from the search.
- **The seven links** name the sections they go to. A script compared the text of
  every link to a guide section with the old titles, and found no other.

Also done, from the review's optional points: a ticket moved by hand in Jira is
given as a second way for a stage to get ahead of its documents; two sentences
about rows of JSON are simpler; three example READMEs say "local web app" for
"viewer".

Two corrections to round 1's account:

- "Each name matches its path" is exact for the new and renamed objects. For 18 of
  the changed ones the path is a shortened form of the name, such as
  `cli/validate-a-project`, "Validate a TCW project". No audit asked to move them.
- Nine capabilities and the term `setup-skill` changed without being declared. Only
  links to renamed terms changed in them, which the rename commands rewrote.

## What the plan or spec got wrong

Criterion 6 forbids the gate's old name in the 4.5.0 changelog, where the line that
announces the rename has to say it.

## Tests

`python scripts/run_tests.py -j 14` at `24225e795`: 11659 passed, 202 skipped in 314 s, in 128 parts, 14 at a time.
