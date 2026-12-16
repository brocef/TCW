## Internal

- `tests/test_repo_lifecycle.py`: the spec-outline binding test now requires
  each outline to be bound exactly once, to the `spec` stage's prompt, with
  its tag condition (`test_each_spec_outline_is_bound_once_to_the_spec_prompt`),
  replacing a check that any stage bound one.
