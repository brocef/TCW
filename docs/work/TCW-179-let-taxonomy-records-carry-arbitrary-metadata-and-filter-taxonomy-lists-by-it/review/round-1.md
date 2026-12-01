---
verdict: accepted
judges: 1
---

# Review — round 1

Reviewed by a read-only reviewer agent that did not write the code, against
the spec, the plan, `capabilities.yaml` and commit `83279a54`. Its three
findings were fixed in `83b64925` before this verdict (below).

## Checks run for this verdict

- Bare `pytest` from the repository root, as CI runs it, after the fixes:
  `8432 passed, 115 skipped in 1264.84s (0:21:04)`.
- `pnpm test`: 18 files, 304 tests passed; `pnpm lint` clean;
  `pnpm exec tsc --noEmit` exit 0; `pnpm check:build` exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
- `documentation-sync`: run at the end of implement. Every entry from
  `tcw work docs` was evaluated: README, the guide topics (taxonomy and
  capabilities, cli, multi-repo, web viewer), both upcoming files, the
  taxonomy skill and `docs/use-cases.md` (S-9) fired and were updated; the
  Jira and configuration-key entries do not fire. The review fix changed
  one sentence of the changelog entry to match the code.

## Acceptance criteria

All 27 met, each checked by the reviewer against the code and tests:

1. Met: `test_ac1_add_with_labels_writes_them`, `test_ac1_show_json_has_labels_after_kind`.
2. Met: `test_ac2_set_changes_only_the_keys_given`.
3. Met: `test_ac3_clearing_writes_null_and_a_second_clear_changes_nothing`.
4. Met: `test_ac4_set_refuses_and_leaves_the_file_unchanged` (five cases).
5. Met: `test_ac5_set_through_a_parents_identifier_writes_the_childs_override` (exits 0, 3, 4).
6. Met: `test_ac6_relabelling_an_inherited_term_writes_an_override_key_by_key`.
7. Met: `test_ac7_list_and_search_filter_on_labels`.
8. Met: `test_ac8_a_malformed_filter_exits_2_before_any_store_is_read`.
9. Met: `test_ac9_the_flat_view_carries_each_projects_labels`, and a hand run of the flat view in a scratch family.
10. Met: `test_ac10_the_filter_does_not_hide_links`.
11. Met: `test_ac11_every_list_and_search_record_has_labels`; schema 2.
12. Met: `test_ac12_show_text_prints_labels_in_key_order`.
13. Met: the six `test_ac13_...` cases; a null in an override validates clean (probe).
14. Met: `serve/test_labels.py::test_ac14_a_web_rename_keeps_the_labels` and the store-level test.
15. Met: `tcw/labels.py` names no axis; key-by-key rule in `combine`, tested on both axes.
16. Met: `test_ac16_capability_records_never_carry_labels`; capabilities output byte-identical before and after (reviewer's comparison).
17. Met: `test_ac17_the_server_answers_the_labels_the_cli_prints`.
18. Met: four "AC 18" tests in `content-views.test.tsx`.
19. Met: server test, client edit test, and (added at review) the client create test.
20. Met: server 400 and 409 tests; client bad-row tests.
21. Met: "AC 21" tests; one case file shared by both matchers.
22. Met: "AC 22" test.
23. Met: `test_combine.py` unit tests and a CLI probe.
24. Met: `test_ac24_...`.
25. Met: `test_ac25_...`, and the spec's exact case by probe.
26. Met: `test_ac26_view_warnings_follow_the_kept_rows`.
27. Met: `test_ac27_removing_the_override_brings_back_the_parents_labels`.

## Records

Every path in `capabilities.yaml` exists and describes what the code does:
`taxonomy/label-a-term` (new), the six changed taxonomy capabilities, `web`,
`web/editing`, and the term `tcw.taxonomy/label`. No record names behavior
the code lacks.

## Findings, and what was done

1. Accepted and fixed: the web editor could not remove a label whose key is
   a name every JavaScript object has, such as `constructor`
   (`labelChanges` used `in`). Now `Object.hasOwn`; test added.
2. Accepted and fixed: a ticked Labels choice could vanish from the facet
   after a scope change, leaving an empty tree with no control to clear it.
   Ticked choices are now always offered; test added.
3. Accepted and fixed: `taxonomy set` that changed nothing rewrote a
   hand-written file in YAML's inline style. "No change" is now judged on
   the stored labels, so the file is left alone; test added. This departs
   from the spec's "byte-for-byte" wording in D4.4 in the direction the
   capability record already describes ("when the file already says so").
4. Accepted: no client test showed create sending labels; added.

The user also viewed the web app in a scratch family and approved it.
