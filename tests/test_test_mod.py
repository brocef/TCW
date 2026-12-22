"""`scripts/test_mod.py` fails when the mod makes a call that speaks for the
person, and when it could not see which calls the mod makes."""
import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "test_mod.py"
spec = importlib.util.spec_from_file_location("test_mod_script", SCRIPT)
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)

LISTED = "  ❯ ./mod/register.tsx calls: $.fs.exists (via isTcwProject), $.ui.open\n"


def test_a_mod_that_only_reads_and_draws_passes():
    assert script.problem_with(LISTED) is None


@pytest.mark.parametrize("call", ["$.prompt.submit", "$.prompt.fill", "$.session.send"])
def test_a_call_that_speaks_for_the_person_is_refused(call):
    assert call in script.problem_with(LISTED.rstrip() + f", {call} (via press)\n")


def test_a_report_without_the_list_of_calls_is_refused():
    assert "did not list" in script.problem_with("Validation passed\n")
