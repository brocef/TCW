"""`scripts/test_mod.py` fails when the mod makes a call that speaks for the
person, when its code has a type error, and when the calls could not be seen."""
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


def test_a_type_error_in_the_mod_is_refused():
    # `claude plugin validate` calls it a warning, and exits 0.
    error = "line 84, column 14: error TS2322: Type 'string' is not assignable to type 'number'."
    problem = script.problem_with(
        f"{LISTED}\n⚠ Found 1 warning:\n\n  ❯ {error}\n\n✔ Validation passed with warnings\n")
    assert error in problem


def test_a_warning_that_is_not_about_the_code_passes():
    assert script.problem_with(
        f"{LISTED}\n⚠ Found 1 plugin directory warning:\n\n"
        "  ❯ .claude-plugin/plugin.json icon: No icon (ICON_MISSING).\n\n"
        "✔ Validation passed with warnings\n") is None
