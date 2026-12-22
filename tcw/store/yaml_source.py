"""Parse YAML text that came from a file, naming that file in any error."""

from __future__ import annotations

from pathlib import Path

import yaml
from tcw.output import path_text


_MISTAGGED = (AttributeError, IndexError, KeyError)


def load(text: str, path: Path | str | None, loader: type = yaml.SafeLoader):
    """`yaml.load(text, Loader=loader)`, with `path` as the name in its errors.

    Handed a plain string, PyYAML calls it `"<unicode string>"` in every error
    position, so a syntax error names no file. Handing it a named stream instead
    fixes the name but drops the excerpt of the offending line and its `^` caret,
    which PyYAML keeps only for a string. Naming the loader built from the string
    keeps both. Two errors still name no file: a character YAML forbids is
    refused while the loader is built, before it has a name, and a duplicate
    key (`UniqueKeyLoader`) is raised with no position at all. A key that is a
    list or mapping (`UniqueKeyLoader`) names the file and its line.

    A value that cannot exist, such as the date `2026-13-45`, is a YAML error
    too. PyYAML builds dates and numbers with Python's own types and lets their
    plain errors out, which name no file and which no reader of a file expects
    (TCW-254): `ValueError`, and for text tagged as another type, such as
    `!!bool x`, whatever its own code ran into (`_MISTAGGED`)."""
    parser = loader(text)
    if path is not None:
        parser.name = path_text(path)
    place = None
    build = parser.construct_object

    def construct_object(node, deep=False):
        nonlocal place
        try:
            return build(node, deep=deep)
        except ValueError:
            place = place or node.start_mark       # the innermost value's
            raise
        except _MISTAGGED:
            if not isinstance(node, yaml.ScalarNode):
                raise                              # a fault of TCW's own reader
            place = place or node.start_mark
            raise ValueError(f"not a value of the type {node.tag}") from None

    parser.construct_object = construct_object
    try:
        return parser.get_single_data()
    except ValueError as error:
        raise yaml.constructor.ConstructorError(None, None, str(error), place) from None
    finally:
        parser.dispose()


def safe_load(text: str, path: Path | str | None = None):
    """`yaml.safe_load(text)`, with `load`'s errors. The one way TCW reads YAML
    with the plain loader: a guard refuses `yaml.safe_load` elsewhere."""
    return load(text, path)


class DuplicateKey(yaml.YAMLError):
    """A mapping holds one key twice. Only `UniqueKeyLoader` refuses it: a
    reader with the plain loader still reads the file."""


class UniqueKeyLoader(yaml.SafeLoader):
    """`yaml.SafeLoader` that refuses a mapping holding the same key twice,
    where PyYAML would silently keep the last. The one copy every reader of a
    configuration file uses."""


def _no_dup_keys(loader: yaml.SafeLoader, node: yaml.MappingNode) -> dict:
    if not isinstance(node, yaml.MappingNode):     # `!!map [a]`, as PyYAML says it
        raise yaml.constructor.ConstructorError(
            None, None, f"expected a mapping node, but found {node.id}", node.start_mark)
    mapping: dict = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=True)
        try:
            hash(key)
        except TypeError:
            # `? [a]` makes a list a key, which no dict can hold. PyYAML's own
            # loader refuses it the same way, with the key's position.
            raise yaml.constructor.ConstructorError(
                None, None, "a mapping key must be a single value, not a list or "
                "mapping", key_node.start_mark) from None
        if key in mapping:
            raise DuplicateKey(f"duplicate key: {key!r}")
        mapping[key] = loader.construct_object(value_node, deep=True)
    return mapping


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_dup_keys)
