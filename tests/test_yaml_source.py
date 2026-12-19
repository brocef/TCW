"""How TCW reads YAML text, and what it says of text it cannot read (TCW-254 D1)."""

from __future__ import annotations

import pytest
import yaml

from tcw.store.yaml_source import UniqueKeyLoader, load, safe_load


@pytest.mark.parametrize("loader", [yaml.SafeLoader, UniqueKeyLoader])
@pytest.mark.parametrize("text, line, reason", [
    ("a: 1\ndue: 2026-13-45\n", 2, "month must be in 1..12"),
    ("a: 1\nb:\n  - x: [1, 2026-02-30]\n", 3, "day"),
    ("n: !!int x\n", 1, "invalid literal"),
    ("a: 1\nn: !!int ''\n", 2, "not a value of the type tag:yaml.org,2002:int"),
    ("a: 1\nn: !!bool x\n", 2, "not a value of the type tag:yaml.org,2002:bool"),
    ("a: 1\nn: !!timestamp abc\n", 2, "not a value of the type"),
    ("a: 1\nn: !!map [a]\n", 2, "expected a mapping node, but found sequence"),
])
def test_a_value_that_cannot_exist_is_a_yaml_error_at_its_line(loader, text, line, reason):
    with pytest.raises(yaml.constructor.ConstructorError) as caught:
        load(text, "some/file.yaml", loader)
    assert f'in "some/file.yaml", line {line},' in str(caught.value)
    assert reason in str(caught.value)


def test_text_with_no_path_is_read_and_refused_the_same_way():
    assert safe_load("a: [1, 2026-12-18]") == yaml.safe_load("a: [1, 2026-12-18]")
    assert safe_load("") is None
    with pytest.raises(yaml.YAMLError, match="month must be in 1..12"):
        safe_load("2026-13-45")


def test_the_other_errors_are_as_they_were():
    with pytest.raises(yaml.YAMLError, match="duplicate key: 'a'"):
        load("a: 1\na: 2\n", "f.yaml", UniqueKeyLoader)
    with pytest.raises(yaml.parser.ParserError, match='in "f.yaml", line 2'):
        load("a: [\n", "f.yaml")
