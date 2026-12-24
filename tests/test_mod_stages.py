"""The mod under `hooks/mod/` names the stages and the priorities itself, since it
asks `tcw` for neither. They must be those of TCW's own tables, in the same order."""

from __future__ import annotations

import re
from pathlib import Path

from tcw.work.model import PRIORITIES, STAGES, completion_stage, discard_stage

MOD = Path(__file__).resolve().parent.parent / "hooks" / "mod"


def words_of(file: str, name: str) -> tuple[str, ...]:
    """The words of the array that a file of the mod calls `name`."""
    source = (MOD / file).read_text(encoding="utf-8")
    found = re.search(rf"^(?:export )?const {name} = \[(.*?)\]", source, re.S | re.M)
    assert found is not None, f"{file} has no array {name}"
    return tuple(re.findall(r'"([^"]+)"', found.group(1)))


def test_the_mods_stages_are_those_of_the_stage_table_in_its_order():
    assert words_of("commands.ts", "STAGES") == tuple(stage.name for stage in STAGES)


def test_the_mods_priorities_are_tcws_highest_first():
    assert words_of("lists.ts", "PRIORITIES") == PRIORITIES


def test_every_stage_but_the_finished_ones_has_instructions():
    """The mod suggests exactly these to the two skills that load a stage's text."""
    assert {stage.name for stage in STAGES if not stage.prompt} == {
        completion_stage(), discard_stage()} == {"completed", "discarded"}
