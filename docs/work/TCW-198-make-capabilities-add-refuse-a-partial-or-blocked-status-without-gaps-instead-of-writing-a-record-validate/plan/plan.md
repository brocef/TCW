# Plan — Make capabilities add refuse a Partial or Blocked status without Gaps, instead of writing a record validate rejects

Spec: [`../spec/spec.md`](../spec/spec.md). Each step leaves the whole suite
passing. Run the suite as CI runs it, with bare `pytest` from the checkout's
root.

## Step 1 — Write the status rule once, and have validation use it

Files changed: `tcw/store/base.py`, `tcw/store/fs.py`.

- In `tcw/store/base.py`, beside `CAP_STATUSES` and `CAP_FIELDS`
  (`:1271-1277`), add `CAP_STATUS_REQUIRES = {"Partial": "Gaps", "Blocked":
  "Blocked by"}` and a function `status_requirement_problems(fields: dict)
  -> list[str]`, which returns `f"{status} requires {field}"` when
  `fields.get("Status")` is a key of the mapping and its field is not a key of
  `fields`, and an empty list otherwise. Presence of the key is the test, as
  today.
- In `FsCapabilitiesStore._field_findings` (`tcw/store/fs.py:3742-3746`),
  replace the two `if` lines inside `if combined:` with one loop calling
  `found(message)` for each message the function returns. Import it from
  `tcw.store.base` with the other capability constants.

Done when: the existing tests asserting the two findings pass unchanged
(`tests/test_capabilities.py`, `tests/test_findings_type.py`,
`tests/test_validate_target.py`, `tests/test_overrides_by_path.py`), and a new
unit test in `tests/test_capabilities.py` checks the function directly for
`Partial` with and without `Gaps`, `Blocked` with and without `Blocked by`,
and `Supported` with neither (no problem). Spec AC 11.

## Step 2 — The store's `add` refuses by default; the web route and three tests opt out

Files changed: `tcw/store/fs.py`, `tcw/serve/records.py`,
`tests/test_capabilities.py`, `tests/test_findings_type.py`,
`tests/test_validate_target.py`, `tests/serve/test_records.py`.

- `FsCapabilitiesStore.add` (`tcw/store/fs.py:3221`) gains a keyword-only
  argument `allow_incomplete: bool = False`.
- After `meta` is complete (after the loop at `:3264-3268` that merges the
  given fields and drops cleared ones) and before the `not nested:` report
  (`:3271-3275`) and `_write_entry` (`:3276`), unless `allow_incomplete` is
  true, call
  `status_requirement_problems(meta)`; if it returns a message, raise
  `UsageError` with that message, then `: give it with --field
  '<field>=<value>'; nothing was written`, where `<value>` is
  `<what is missing>` for `Gaps` and `<capability>` for `Blocked by`. Only
  one status can be set, so there is at most one message.
- In `create_capability` (`tcw/serve/records.py:312`), pass
  `allow_incomplete=True` to `store.add`, with a comment: the create form has
  no input for `Gaps` or `Blocked by`, and the route saves the record and
  reports the finding as a warning, so a person can create the capability
  and then fill the field in by editing it; refusing here would make
  `Partial` and `Blocked` impossible to save from the page.
- Pass `allow_incomplete=True` in the three tests that make such records
  through the store to test validation: `tests/test_findings_type.py:44`,
  `tests/test_validate_target.py:101-102` and `tests/serve/test_records.py:191`.
- Tests, calling the store directly: with no `allow_incomplete` argument,
  `add("a", status="Partial")` raises `UsageError` mentioning
  `Partial requires Gaps` and leaves no `a` folder; `add("b",
  status="Blocked")` likewise for `Blocked by`; `add("c", status="Partial",
  fields={"Gaps": "x"})` writes; `add("d", status="Partial", fields={"Gaps":
  None})` raises. With `allow_incomplete=True`, `add("e", status="Partial")`
  writes. Spec AC 15.

Done when: those tests pass and the whole suite passes. Before this step is
done, search for every other caller of the capabilities store's `add`
(`grep -rn "\.add(" tcw tests evals scripts` filtered to capabilities
stores) and confirm none of them makes a `Partial` or `Blocked` record
without its field; any that does is either given the field or, with a reason
written beside it, `allow_incomplete=True`.

## Step 3 — `tcw capabilities add` takes `--field`, and keeps the store's check on

Files changed: `tcw/capabilities/cli.py`, `tests/test_capabilities_cli_contract.py`.

- In the `add` parser (`tcw/capabilities/cli.py:285-309`):
  - `--status`: remove `default="Missing"`; keep `choices` and the help text
    "initial status (default: Missing)".
  - Add `--field`, `action="append"`, `metavar="K=V"`, help: "set one
    metadata field; repeat for more fields (a list field such as Subject
    takes a,b,c); Partial requires Gaps and Blocked requires Blocked by".
  - Add one example to `examples=[...]`:
    `capabilities add billing/refund 'Refund a payment' --status Partial --field 'Gaps=No partial refunds'`.
- In `_add` (`:98-106`): build `fields = _fields(args, alone=True)`, which
  holds `Status` when `--status` or `--field Status=...` was given, and call
  `st.add(..., fields=fields or None, ...)` without a `status` argument and
  without `allow_incomplete`, so the store's default check applies. The store seeds `Status: Missing` and lets a
  given `Status` field win over it (`tcw/store/fs.py:3257-3268`), so the
  default and the merging stay the store's alone.
- Tests in `tests/test_capabilities_cli_contract.py`, using its `project`
  and `run` fixtures, one per spec criterion 1-4 and 6-10: each checks the
  exit code, the message text named in the criterion, standard output, and
  for a refusal that the folder does not exist afterwards. Criterion 5 is one
  test running `validate` after criteria 3 and 4's commands and asserting
  exit 0.

Done when: those tests pass; `tests/test_cli_help_standard.py`,
`tests/test_documented_cli_surface.py` and `tests/test_cli_contract.py` pass;
`tcw capabilities add --help` shows `--field K=V` (spec AC 13).

## Step 4 — Prove the web app behaves as before

Files changed: `tests/serve/test_records.py`.

- `create_capability` already passes `allow_incomplete=True` (step 2), so it
  keeps its save-then-warn behavior.
- Add a test beside `test_create_a_capability` (`:127`) that posts
  `{"path": "half", "status": "Partial"}`, asserts status 201, and asserts
  that the answer's `warnings` include a finding whose message is
  `Partial requires Gaps`. Spec AC 12.

Done when: the test passes.

## Step 5 — Documentation Sync

Evaluated against `tcw work docs`:

- **`skills/<component>/SKILL.md` [Skill-Driven-Component] — fires.**
  `skills/capabilities/SKILL.md:71`, the "New capability" bullet: keep the
  sentence about `Partial` and `--field Gaps=<text>`, and add that `Blocked`
  needs its `Blocked by` field the same way (`--field "Blocked by=<capability>"`),
  and that `add` refuses either status without its field (exit 2), writing
  nothing. Also `skills/setup/references/capabilities.md:27`, which shows
  `add ... --status <Status>`: add the same one-line note.
- **`docs/guide/<topic>.md` [Guide-Topic-Change] — fires.**
  `docs/guide/taxonomy-and-capabilities.md`, the paragraph at `:506`
  ("Adding a capability (`tcw capabilities add <path> --status <status>`)"):
  add a sentence that `Partial` and `Blocked` need their field given in the
  same command with `--field`, with one unmarked inline example. Do not
  change the samples marked `<!-- tcw-example: ... -->`; they are captured
  output. `docs/guide/cli.md` lists no per-command options for `add`
  (checked: `:116`, `:472`, `:496`), so it does not change.
- **`docs/release-notes/upcoming/<folder>.md` [Public-API] — fires.** New
  file `docs/release-notes/upcoming/TCW-198-make-capabilities-add-refuse-a-partial-or-blocked-status-without-gaps-instead-of-writing-a-record-validate.md`:
  `add` takes `--field`; `Partial` without `Gaps` and `Blocked` without
  `Blocked by` are refused rather than written; a script that added and then
  set the field should give `--field` to `add` instead.
- **`docs/changelogs/upcoming/<folder>.md` [Any-Code-Change] — fires.** New
  file of the same name under `docs/changelogs/upcoming/`: under `## Added`,
  `--field` on `capabilities add`; under `## Changed`, the refusal (exit 2)
  by default in `FsCapabilitiesStore.add`, with `allow_incomplete=True`
  to skip it (passed, outside tests, only by the web create route); under
  `## Internal`, `CAP_STATUS_REQUIRES` and `status_requirement_problems` shared
  with validation.
- **The capability record** (declared in `capabilities.yaml`):
  `docs/capabilities/capabilities/add-a-capability/description.md`, first
  paragraph: add that `--field K=V` sets any field at creation, as on `set`,
  and that a status needing a field (`Partial` needs `Gaps`, `Blocked` needs
  `Blocked by`) given without it is refused with exit 2, writing nothing.
- **`examples/<setup>/README.md` [Public-API] — does not fire.** No example
  README shows `add` with `Partial` or `Blocked` (checked with grep for
  `Gaps` and `--status Partial` in `examples/*/README.md`).
- **`README.md`, `CONTRIBUTING.md`, `docs/development/documentation.md`,
  `docs/guide/jira.md`, `skills/configure/references/`,
  `docs/development/use-cases.md`** — do not fire: no installation, workflow,
  file layout, Jira behavior, configuration key or setup changes.

Done when: `tests/test_documentation_layout.py`,
`tests/test_documented_cli_surface.py`, `tests/test_doc_samples.py` and
`tcw validate` pass.

## Verification

- Run the spec's QA plan by hand in a new scratch project (`git init`,
  `tcw project new --id demo`), with the `tcw` from this checkout, and record
  the output in the implement round.
- Open `tcw serve` in the scratch project and create a capability with
  Status `Partial` from the page: it is saved and the page shows the
  "Partial requires Gaps" warning, as before. The test in step 4 covers the
  route; this checks the page still shows it.
