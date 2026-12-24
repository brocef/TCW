"""`scripts/test_mod.py` fails when the mod makes a call that speaks for the
person, when it reads or fills the prompt box in more than one place, when its code has a type error, and when the calls could not be seen."""
import importlib.util
import re
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "test_mod.py"
spec = importlib.util.spec_from_file_location("test_mod_script", SCRIPT)
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)

LISTED = "  ❯ ./mod/register.tsx calls: $.fs.exists (via isTcwProject), $.ui.open\n"


def test_a_mod_that_only_reads_and_draws_passes():
    assert script.problem_with(LISTED) is None


@pytest.mark.parametrize("call", ["$.prompt.submit", "$.session.send"])
def test_a_call_that_speaks_for_the_person_is_refused(call):
    assert call in script.problem_with(LISTED.rstrip() + f", {call} (via press)\n")


THROUGH = "$.prompt.fill (via putInPrompt), $.prompt.read (via putInPrompt)"


def test_the_prompt_box_may_be_read_and_filled_through_its_one_function():
    assert script.problem_with(f"{LISTED.rstrip()}, {THROUGH}\n") is None


@pytest.mark.parametrize("call", ["$.prompt.fill", "$.prompt.read"])
@pytest.mark.parametrize("via", [
    "", " (via press)", " (via press, putInPrompt)", " (via putInPromptToo)"])
def test_the_prompt_box_may_not_be_read_or_filled_in_another_way(call, via):
    # The list may go over several lines, and only one of them may be wrong.
    right = f"{LISTED.rstrip()}, {THROUGH}\n"
    wrong = f"  ❯ ./mod/register.tsx calls: $.fs.read, {call}{via}\n"
    assert f"may call {call}," in script.problem_with(right + wrong)
    assert f"may call {call}," in script.problem_with(wrong + right)


def test_the_mod_has_one_function_with_the_name_that_may_use_the_prompt_box():
    # The report names functions, and would not tell two of the same name apart.
    declared = re.compile(
        rf"\b(?:(?:function\b\s*\*?\s*|(?:const|let|var|async|as)\s+){script.FILLER}\b"
        rf"|{script.FILLER}\s*[:=])")
    mod = SCRIPT.parent.parent / "hooks" / "mod"
    found = [
        file.name for file in sorted(mod.rglob("*.ts*"))
        if not file.name.endswith(".test.ts")
        for _ in declared.findall(file.read_text(encoding="utf-8"))]
    assert found == ["prompt.ts"]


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
