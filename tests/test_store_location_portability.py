"""TCW-234 AC2: a store location in the shared file is refused when it is
absolute on any system, since every machine reads that file; on Windows a
`/x` has no drive, and `Path.is_absolute()` alone passed it."""

from __future__ import annotations

import pytest

from tcw.config import store_location_problem


@pytest.mark.parametrize("value", ["/tmp/x", "\\x", "C:/x", "C:\\x", "c:x", "~/x"])
def test_a_location_absolute_on_any_system_is_refused_on_every_system(value):
    problem = store_location_problem("work.path", value)
    assert problem is not None and problem.startswith(
        "work.path must be a path relative to the project"), problem


@pytest.mark.parametrize("value", ["a/b", "../trees/work", "docs/work",
                                   "tcw://lib.path/docs/work", "1:x", "é:x"])
def test_a_relative_location_or_an_address_is_kept(value):
    assert store_location_problem("work.path", value) is None
