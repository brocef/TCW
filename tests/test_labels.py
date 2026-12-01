"""The shared label rules (TCW-179 plan step 1): the checks of a label's
key and value, the `K=V` changes `add` and `set` take, the filter `list`
and `search` take, and the matching. The filter cases live in
`tests/fixtures/label-filter-cases.json`, which the web client's matcher
test reads too (spec D9.4), so the two cannot drift apart."""

import datetime
import json
from pathlib import Path

import pytest

from tcw.errors import UsageError
from tcw.labels import (labels_problems, matches, parse_changes, parse_filter,
                        row_matches, usable, value_problem)

CASES = json.loads((Path(__file__).parent / "fixtures" / "label-filter-cases.json")
                   .read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES["match"], ids=lambda c: f"{c['filter']}-{c['labels']}")
def test_filter_case(case):
    f = parse_filter(case["filter"])
    if case["entries"]:
        assert row_matches(case["labels"], case["entries"], f) is case["keep"]
    else:
        assert matches(case["labels"], f) is case["keep"]
        assert row_matches(case["labels"], [], f) is case["keep"]


@pytest.mark.parametrize("case", CASES["malformed"], ids=lambda c: repr(c["filter"]))
def test_malformed_filter_is_a_usage_error(case):
    with pytest.raises(UsageError):
        parse_filter(case["filter"])


def test_the_case_file_has_cases_the_web_client_can_run():
    simple = [c for c in CASES["match"]
              if all("=" in t and "!=" not in t for t in c["filter"])]
    assert len(simple) >= 5


@pytest.mark.parametrize("key,value", [("audience", "public"), ("a1-b2", "x y"),
                                       ("a", None)])
def test_good_entries(key, value):
    assert value_problem(key, value) is None


@pytest.mark.parametrize("key,value,words", [
    ("Bad_Key", "x", "lowercase"),
    ("a", "", "empty"),
    ("a", "x\ny", "line"),
    ("a", 3, "quote"),
    ("a", True, "quote"),
    ("a", datetime.date(2026, 1, 1), "quote"),
    ("a", ["x"], "text"),
    (3, "x", "text"),
])
def test_bad_entries(key, value, words):
    problem = value_problem(key, value)
    assert problem is not None and words in problem


def test_labels_problems():
    assert labels_problems(None) == []
    assert labels_problems({}) == []
    assert labels_problems({"a": "x", "b": None}) == []
    assert labels_problems(["a"]) and "mapping" in labels_problems(["a"])[0]
    assert labels_problems("x")
    assert len(labels_problems({"Bad": "x", "a": 3})) == 2


def test_parse_changes():
    assert parse_changes(["a=x", "b=y=z"], allow_clear=False) == {"a": "x", "b": "y=z"}
    assert parse_changes(["a="], allow_clear=True) == {"a": None}
    for bad in (["a"], ["Bad=x"], ["a=x", "a=y"], ["=x"]):
        with pytest.raises(UsageError):
            parse_changes(bad, allow_clear=True)
    with pytest.raises(UsageError):
        parse_changes(["a="], allow_clear=False)
    with pytest.raises(UsageError):
        parse_changes(["a=x\ny"], allow_clear=True)


def test_usable():
    assert usable(None) == {}
    assert usable(["a"]) == {}
    assert usable("x") == {}
    assert usable({"a": "x", "b": None, "c": 3, 4: "y", "d": ""}) == {"a": "x", "b": None}
