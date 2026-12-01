"""Labels: key and value pairs a project puts on its records (TCW-179).

TCW gives a label no meaning; the project decides what it means. This module
holds the rules every reader and writer shares, and it names no axis, so
capabilities can take labels later without a second copy (spec Goal 6):

- `value_problem` and `labels_problems`: what a stored label may be (D2);
- `parse_changes`: the `K=V` list `add` and `set` take (D4.3);
- `parse_filter`, `matches` and `row_matches`: the filter `list` and
  `search` take, and how a record or a grouped row is matched (D6);
- `usable`: the labels a declaration contributes when combined, which never
  raises over a malformed one (D3).
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from typing import Any, Iterable

from tcw.errors import UsageError
from tcw.project_files import KEY_PATTERN

#: The state-file key, the JSON key and the name of the option's subject.
LABELS_KEY = "labels"

_KEY_RULE = "lowercase letters and digits in words joined by single hyphens"


def key_problem(key: Any) -> str | None:
    """Why `key` cannot be a label's key, or None."""
    if not isinstance(key, str):
        return f"label key {key!r} must be text"
    if not KEY_PATTERN.fullmatch(key):
        return f"label key '{key}' must be {_KEY_RULE}"
    return None


def value_problem(key: Any, value: Any) -> str | None:
    """Why one stored entry `key: value` is not a label (D2), or None. A
    value is non-empty text on one line, or None, the clear value."""
    problem = key_problem(key)
    if problem is not None:
        return problem
    if value is None:
        return None
    if isinstance(value, (bool, int, float, datetime.date, datetime.datetime)):
        # YAML reads an unquoted yes, on, true, number or date as one of
        # these (D2): say how to keep it as text.
        return (f"label '{key}': {value!r} is not text; quote it to keep it as "
                f"text, e.g. {key}: \"{value}\"")
    if not isinstance(value, str):
        return f"label '{key}' must be text, not {type(value).__name__}"
    if not value:
        return f"label '{key}' is empty; give a value, or null to clear it"
    if "\n" in value or "\r" in value:
        return f"label '{key}' must be one line; its value holds a line break"
    return None


def labels_problems(raw: Any) -> list[str]:
    """Every problem with a stored `labels` value (D7): None, or a mapping
    whose every entry passes `value_problem`."""
    if raw is None:
        return []
    if not isinstance(raw, dict):
        return [f"labels must be a mapping of key to text, not {type(raw).__name__}"]
    return [p for k, v in raw.items() if (p := value_problem(k, v)) is not None]


def usable(raw: Any) -> dict[str, str | None]:
    """The entries a declaration's `labels` contributes when combined (D3):
    none when it is not a mapping, and an entry only when its key is text and
    its value is non-empty text or None. Never raises."""
    if not isinstance(raw, dict):
        return {}
    return {k: v for k, v in raw.items()
            if isinstance(k, str) and (v is None or (isinstance(v, str) and v))}


def parse_changes(texts: Iterable[str], *, allow_clear: bool) -> dict[str, str | None]:
    """The `--label K=V` options of `add` (`allow_clear=False`) or `set`
    (`allow_clear=True`, where `K=` clears `K`), in the order given. A usage
    error for an option with no `=`, a bad key or value, or a key given
    twice (D4.3)."""
    changes: dict[str, str | None] = {}
    for text in texts:
        if "=" not in text:
            raise UsageError(f"--label takes K=V, got '{text}'")
        key, value = text.split("=", 1)
        if key in changes:
            raise UsageError(f"--label: key '{key}' given more than once")
        if not value:
            if not allow_clear:
                raise UsageError(f"--label {text}: give a value")
            changes[key] = None
            if (problem := key_problem(key)) is not None:
                raise UsageError(f"--label: {problem}")
            continue
        if (problem := value_problem(key, value)) is not None:
            raise UsageError(f"--label: {problem}")
        changes[key] = value
    return changes


@dataclass(frozen=True)
class Filter:
    """A parsed `--label` filter (D6): `equal` maps each key to the values
    any of which it may have; `unequal` holds `(K, V)` pairs that must not
    hold; `present` the keys that must be there."""
    equal: tuple[tuple[str, tuple[str, ...]], ...] = ()
    unequal: tuple[tuple[str, str], ...] = ()
    present: tuple[str, ...] = ()

    def __bool__(self) -> bool:
        return bool(self.equal or self.unequal or self.present)


def parse_filter(texts: Iterable[str]) -> Filter:
    """The `--label` options of `list` or `search`: `K=V`, `K!=V` or `K`
    (D6.1-6.3). A usage error for anything malformed (D6.7)."""
    equal: dict[str, list[str]] = {}
    unequal: list[tuple[str, str]] = []
    present: list[str] = []
    for text in texts:
        # `!=` first, so `a!=b` is never read as the key `a!`.
        if "!=" in text and text.index("!=") < text.find("=") + 1:
            key, value = text.split("!=", 1)
            kind = "unequal"
        elif "=" in text:
            key, value = text.split("=", 1)
            kind = "equal"
        else:
            key, value, kind = text, None, "present"
        if not key:
            raise UsageError(f"--label '{text}': give a key")
        if (problem := key_problem(key)) is not None:
            raise UsageError(f"--label '{text}': {problem}")
        if kind != "present" and not value:
            raise UsageError(f"--label '{text}': give a value after "
                             f"{'!=' if kind == 'unequal' else '='}")
        if kind == "equal":
            equal.setdefault(key, []).append(value)
        elif kind == "unequal":
            unequal.append((key, value))
        else:
            present.append(key)
    return Filter(tuple((k, tuple(v)) for k, v in equal.items()), tuple(unequal),
                  tuple(present))


def matches(labels: dict, f: Filter) -> bool:
    """Whether one record's labels satisfy `f` (D6.4): for each key named by
    `K=V`, any of its values; and every `K!=V` and `K`."""
    for key, values in f.equal:
        if labels.get(key) not in values:
            return False
    for key, value in f.unequal:
        if labels.get(key) == value:
            return False
    return all(key in labels for key in f.present)


def row_matches(labels: dict, entries: Iterable[dict], f: Filter) -> bool:
    """D6.5 for a grouped row: the shown record's labels match, or any one
    entry of its `labels-by-project` does, each tested on its own."""
    return matches(labels, f) or any(matches(e, f) for e in entries)
