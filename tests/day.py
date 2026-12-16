"""One day for the whole test run (TCW-214).

A new work item's folder is named by the day it is made on. A test that
names that folder itself must agree with the command about which day that
is, and a run that crosses midnight must not make them disagree. So:

- **A command run in this process** names folders with `TODAY`: the autouse
  fixture `_one_day_per_run` in `tests/conftest.py` gives
  `tcw.work.fs_backend.today` this day for every test. A test imports
  `TODAY` from here, never computes its own with `date.today()`.
- **A command run as a separate process** uses the real clock, which the
  fixture cannot reach. Run it through `days_across`, take the day from what
  it printed, and check that the day is one of those the call ran across.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Callable, TypeVar

#: The day the run started, as a date and as `YYYY-MM-DD`.
TODAY_DATE = date.today()
TODAY = TODAY_DATE.isoformat()

#: A day as a folder or slug starts with it.
DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

T = TypeVar("T")


def days_across(call: Callable[[], T]) -> tuple[T, set[str]]:
    """`call()`'s result, and the days it ran across (`YYYY-MM-DD`): one,
    or two when midnight passed during it."""
    before = date.today()
    result = call()
    after = date.today()
    return result, {before.isoformat(), after.isoformat()}
