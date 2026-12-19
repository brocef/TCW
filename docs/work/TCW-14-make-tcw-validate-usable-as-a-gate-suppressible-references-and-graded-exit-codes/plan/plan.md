# Plan — Make tcw validate usable as a gate: suppressible references and graded exit codes

It starts after the changes now waiting on branches are on `main`: several of them touch `tcw/validate.py`. The tests pass after each step.

## Steps

1. **Findings know their check.** `tcw/findings.py`: `Finding` gets `check: str = ""` and `missing_link: bool = False`, both left out of comparison, and the list of check names in their order. `tcw/validate.py`: each finding is given its check where it is made. The findings stay in one list, in the order of the files: two lists, as this step first said, would have put all links after all files and so changed standard output. `tcw/cli.py`: `collect_findings` gives the projects, the manifests and the load order theirs.
   _Proof:_ a new `tests/test_validate_checks.py` asks for the check of one finding of each kind. `tests/test_validate.py` and `tests/test_validate_command.py` pass unchanged.
2. **Checks that did not run say so.** `tcw/validate.py` and `tcw/cli.py`: a record of the checks run, passed along as `notes` is. Each early end sets the reason for the checks it skips: a problem in the project graph, overlapping stores, a YAML problem, a store that is missing or cannot open, an inheritance gap (`_run_check`, `_work_findings`), and a configuration problem. A check for which neither a run nor a reason was recorded is an error in the program, and fails the test.
   _Proof:_ criterion 9, one test for each early end.
3. **The closing lines.** `tcw/cli.py`: `_report` prints them between the lines about the run and the count. `_cmd_validate` adds `jira`.
   _Proof:_ criteria 10 and 11. `tests/test_validate_output_order.py` gets the new lines. Tests that compare the whole of standard error are changed, and no test of standard output.
4. **The mark.** `tcw/validate.py`: a function beside `links_outside_code` that gives each link with whether it is marked, and each mark that marks nothing. `links_outside_code` itself stays as it is, since `tcw/rewrite.py` uses it. `_file_findings` asks `resolve_address` as today, and leaves out a marked link only for the outcome `MISSING`; `ResolveResult` in `tcw/refs.py` already carries the outcome for `UNRESOLVED`. `tcw/locate.py` must change too, which this plan first missed: where a folder on the way to the object cannot be read, the lookup answered `MISSING`, so a mark would have hidden it. It now answers `ERROR`.
   _Proof:_ a new `tests/test_known_missing_links.py` for criteria 1 and 4 to 8.
5. **The option.** `tcw/cli.py`: `--allow` with the one choice `dangling-links`, the exit code in `_report`, and `, allowed` on the line of `links`.
   _Proof:_ criteria 2, 3 and 12, the last in `tests/work/jira/test_jira_validate_remote.py`.
6. **The web app.** No change to its code. `tests/serve/test_records.py` gets a test that a save with a marked link gives no warning.

The riskiest is step 2: a `pass` for a check that did not run is worse than no line at all. It comes before anything is printed.

## Documentation

- `docs/guide/linking-and-validation.md` [Guide-Topic-Change]: the mark, the option, the closing lines, and the rows for the new warnings.
- `docs/guide/cli.md` [Guide-Topic-Change]: the examples of codes 0 and 1.
- `docs/development/use-cases.md` [Project-Setup-Change]: UC-6 and S-6 name the skipped checks and the option.
- `docs/release-notes/upcoming/` [Public-API] and `docs/changelogs/upcoming/` [Any-Code-Change]: one file each, named by the item's folder.
- The records `cli/validate-a-project` and `cli/mark-a-link-as-known-to-be-missing`.
- Checked when the code is done: `examples/<setup>/README.md` [Public-API], where one shows what `tcw validate` prints, and `skills/capabilities/SKILL.md` [Skill-Driven-Component], which speaks of its exit code.

## Verification

- By hand, the eight scenarios of the QA plan. The eighth looks at the page in `tcw serve`, also with the link in a table and in a list: whether the comment stays hidden there was assumed by an adviser, and not tried.
- The qa verdict is Brian's: this changes what every user of `tcw validate` sees.
