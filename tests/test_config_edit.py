"""Editing one key of `tcw-config.yaml` in place (spec:
2026-09-21-keep-comments-and-formatting-when-tcw-writes-a-key-into-tcw-config-yaml).

Pure text in, text out: no store, no git. The command-level half — raw bytes on
disk, the git index, refusals leaving everything alone — is
`tests/test_config_edit_writers.py`.
"""

from pathlib import Path

import pytest
import yaml

from tcw import __version__
from tcw.project_files import version_line
from tcw.store import config_edit
from tcw.store.config_edit import (
    ConfigEditRefused, Remove, SetId, SetList, SetScalar, edit_text,
)

PATH = Path("/node/tcw-config.yaml")


def edit(text, *edits):
    return edit_text(PATH, text, list(edits))


def assert_only_added(before: str, after: str, *added: str) -> None:
    """`after` is `before` with exactly the lines `added` inserted, in order —
    the one assertion every "nothing else changed" test goes through."""
    old, new = before.splitlines(keepends=True), after.splitlines(keepends=True)
    remaining = list(new)
    for line in added:
        assert line in remaining, f"{line!r} not added:\n{after}"
        remaining.remove(line)
    assert remaining == old, f"lines other than the added ones changed:\n{after}"


def assert_only_removed(before: str, after: str, *removed: str) -> None:
    assert_only_added(after, before, *removed)


# ── scalars, new keys, new sections ──────────────────────────────────────────

ANNOTATED = """\
# Node configuration for the web app.
# Keep the tracker query in sync with the board.
id: web
taxonomy:
    path: docs/taxonomy   # shared with the api
work:
    lifecycle:
        # the spec stage runs our own checklist
        spec: [checklist]
    tracker:
        candidate-query: "project = WEB AND status in ('To Do', 'In Progress') AND labels = tcw ORDER BY rank"
# trailing note
"""


def test_a_new_key_goes_into_the_existing_section_at_its_indentation():
    after = edit(ANNOTATED, SetList("taxonomy", "extends", ("shared",)))
    assert_only_added(ANNOTATED, after, "    extends:\n", "        - shared\n")
    assert after.index("extends:") < after.index("work:")


def test_a_comment_after_the_section_stays_below_it():
    text = "taxonomy:\n  path: t\n# about work\nwork:\n  tags: [a]\n"
    after = edit(text, SetList("taxonomy", "extends", ("x",)))
    assert after == "taxonomy:\n  path: t\n  extends:\n    - x\n# about work\nwork:\n  tags: [a]\n"


def test_a_missing_section_is_appended_at_the_end():
    after = edit(ANNOTATED, SetList("capabilities", "extends", ("shared",)))
    assert after == ANNOTATED + "capabilities:\n    extends:\n        - shared\n"


def test_a_missing_section_goes_before_a_document_end_marker():
    text = "id: a\n...\n"
    assert edit(text, SetScalar("work", "path", "w")) == "id: a\nwork:\n  path: w\n...\n"


def test_a_file_without_a_final_line_break_gets_the_new_key_on_its_own_line():
    after = edit("id: a", SetScalar("work", "path", "w"))
    assert after == "id: a\nwork:\n  path: w\n"


def test_a_replaced_scalar_keeps_the_comment_after_it():
    after = edit(ANNOTATED, SetScalar("taxonomy", "path", "docs/tax"))
    assert "    path: docs/tax   # shared with the api\n" in after
    assert_only_added(ANNOTATED.replace("docs/taxonomy", "docs/tax"), after)


def test_a_scalar_that_needs_quoting_is_quoted():
    after = edit("id: a\n", SetScalar("work", "path", "a: b"))
    assert yaml.safe_load(after)["work"]["path"] == "a: b"


# ── nulls ────────────────────────────────────────────────────────────────────

def test_a_section_stub_keeps_its_commented_children():
    text = "taxonomy:\n  # extends:\n  #   - old\nwork:\n  tags: [a]\n"
    after = edit(text, SetList("taxonomy", "extends", ("x",)))
    assert after == ("taxonomy:\n  extends:\n    - x\n  # extends:\n  #   - old\n"
                     "work:\n  tags: [a]\n")


def test_an_empty_key_keeps_the_comment_on_its_line():
    text = "taxonomy:\n  extends: # inherited\n  path: t\n"
    after = edit(text, SetList("taxonomy", "extends", ("x",)))
    assert after == "taxonomy:\n  extends: # inherited\n    - x\n  path: t\n"


def test_an_explicit_null_scalar_is_replaced():
    assert edit("work:\n  path: ~  # set me\n", SetScalar("work", "path", "w")) \
        == "work:\n  path: w  # set me\n"


# ── id ───────────────────────────────────────────────────────────────────────

def test_id_goes_below_the_leading_comment_block():
    text = "# header\n\nwork:\n  path: w\n"
    assert edit(text, SetId("proj")) == "# header\n\nid: proj\nwork:\n  path: w\n"


def test_id_goes_after_a_document_start_marker():
    assert edit("---\nwork: {}\n", SetId("p")) == "---\nid: p\nwork: {}\n"


def test_a_null_id_is_replaced():
    after = edit("id: null\n# keep me\nwork: {}\n", SetId("p"))
    assert after == "id: p\n# keep me\nwork: {}\n"


def test_id_in_a_comment_only_file_is_appended():
    assert edit("# just a note\n", SetId("p")) == "# just a note\nid: p\n"


# ── removal ──────────────────────────────────────────────────────────────────

def test_removing_a_key_deletes_only_its_lines():
    text = "taxonomy:\n  path: t\n  # inherited\n  extends:\n    - a\nwork: {}\n"
    after = edit(text, Remove("taxonomy", "extends"))
    assert_only_removed(text, after, "  extends:\n", "    - a\n")


def test_removing_a_block_list_keeps_the_comment_after_it():
    text = "taxonomy:\n  extends:\n    - a\n  # about the path\n  path: t\n"
    after = edit(text, Remove("taxonomy", "extends"))
    assert after == "taxonomy:\n  # about the path\n  path: t\n"


def test_a_new_key_after_a_block_list_goes_above_the_comment_that_follows_it():
    text = "work:\n  tags:\n    - a\n# about taxonomy\ntaxonomy: {}\n"
    after = edit(text, SetScalar("work", "path", "w"))
    assert after == "work:\n  tags:\n    - a\n  path: w\n# about taxonomy\ntaxonomy: {}\n"


def test_removing_the_last_key_removes_the_section_line_too():
    text = "id: n\ntaxonomy:\n  extends: [a]\nwork: {}\n"
    assert edit(text, Remove("taxonomy", "extends")) == "id: n\nwork: {}\n"


def test_removing_the_last_key_keeps_a_comment_above_it():
    text = "id: n\ntaxonomy:\n  # why we inherit\n  extends: [a]\n"
    assert edit(text, Remove("taxonomy", "extends")) == "id: n\n  # why we inherit\n"


# ── line endings and byte-order mark ─────────────────────────────────────────

def test_windows_line_endings_are_kept_on_every_line():
    text = ANNOTATED.replace("\n", "\r\n")
    after = edit(text, SetList("taxonomy", "extends", ("shared",)))
    assert "\n" not in after.replace("\r\n", "")
    assert "    extends:\r\n        - shared\r\n" in after


def test_a_byte_order_mark_is_kept():
    after = edit("\ufeffid: a\nwork:\n  tags: [x]\n", SetId("a"), SetScalar("work", "path", "w"))
    assert after.startswith("\ufeffid: a\n")
    after = edit("\ufeffwork:\n  tags: [x]\n", SetId("p"))
    assert after == "\ufeffid: p\nwork:\n  tags: [x]\n"


# ── missing, empty, comment-only ─────────────────────────────────────────────

@pytest.mark.parametrize("text", [None, "", "  \n\n"])
def test_a_missing_or_empty_file_is_written_in_full(text):
    """Written in full, with the version line first (TCW-106 Design 3.1)."""
    after = edit(text, SetId("p"), SetScalar("work", "path", "w"))
    assert after.startswith(version_line())
    assert yaml.safe_load(after) == {"tcw-version": __version__, "id": "p",
                                     "work": {"path": "w"}}


def test_nothing_to_change_returns_none():
    assert edit("id: p\n", SetId("p")) is None
    assert edit(None, Remove("taxonomy", "extends")) is None


# ── refusals ─────────────────────────────────────────────────────────────────

def refused(text, *edits) -> str:
    with pytest.raises(ConfigEditRefused) as caught:
        edit(text, *edits)
    message = str(caught.value)
    assert message.startswith(f"{Path(PATH).as_posix()}: cannot "), message
    assert "would lose its comments and formatting" in message
    return message


def test_a_flow_section_needing_a_new_key_is_refused_with_a_brace_instruction():
    message = refused("taxonomy: {path: docs/t}\n", SetList("taxonomy", "extends", ("acme",)))
    assert "(`taxonomy` is written inside braces)" in message
    assert "inside the braces" in message
    assert ", extends: [acme]" in message
    assert "taxonomy:\n" not in message       # never a restated section


def test_a_value_inside_a_flow_section_may_still_be_replaced():
    text = "work: {path: a, tags: [x]}  # note\n"
    assert edit(text, SetScalar("work", "path", "b")) == "work: {path: b, tags: [x]}  # note\n"


def test_an_alias_target_is_refused():
    message = refused("base: &t [a]\nwork:\n  tags: *t\n", SetList("work", "tags", ("a", "b")))
    assert "(`work.tags` is an alias)" in message


def test_removing_a_value_that_carries_an_aliased_anchor_is_refused():
    text = "taxonomy:\n  extends: &ids [a]\ncapabilities:\n  extends: *ids\n"
    message = refused(text, Remove("taxonomy", "extends"))
    assert message.startswith(f"{Path(PATH).as_posix()}: cannot remove taxonomy.extends ")


def test_a_block_scalar_target_is_refused():
    refused("taxonomy:\n  path: |\n    docs/t\n", SetScalar("taxonomy", "path", "x"))


def test_a_flow_top_level_is_refused():
    message = refused("{id: a, work: {path: w}}\n", SetScalar("taxonomy", "path", "t"))
    assert "one `{…}` mapping" in message
    assert "existing `taxonomy` section" not in message     # there is none


def test_a_non_mapping_section_is_refused():
    refused("work: docs/work\n", SetList("work", "tags", ("a",)))


def test_a_removal_message_does_not_restate_the_section():
    message = refused("taxonomy: {extends: [a], path: t}\n", Remove("taxonomy", "extends"))
    assert "delete" in message and "leaving its other keys" in message
    assert "taxonomy:\n" not in message


def test_an_add_message_says_not_to_add_a_second_section():
    # `b` before `a` makes it a reorder, and the comment inside forbids that.
    text ="taxonomy:\n  path: t\n  extends:\n    - b # note\n    - a\n"
    message = refused(text, SetList("taxonomy", "extends", ("a", "b", "c")))
    assert "do not add a second one" in message
    assert "extends: [a, b, c]" in message


# ── the verifier catches what the editor could get wrong ─────────────────────

def test_the_verifier_refuses_a_comment_lost_outside_the_edit():
    original = "id: a  # keep\nwork: {}\n"
    new = "id: a\nwork: {}\n"
    with pytest.raises(ConfigEditRefused):
        config_edit._verify(PATH, original, new, [], set(), {"id": "a", "work": {}},
                            instruction="x")


def test_the_verifier_refuses_an_edit_over_an_anchor():
    # Means what it says, parses, and stays inside its span — refused only
    # because it rewrites an anchor, which changes every key that aliases it.
    original = "a: &x [1]\nb: *x\n"
    span = config_edit._Replacement(3, 9, "&x [2]")
    with pytest.raises(ConfigEditRefused, match="anchor"):
        config_edit._verify(PATH, original, "a: &x [2]\nb: *x\n", [span], set(),
                            {"a": [2], "b": [2]}, instruction="x")


def test_the_verifier_refuses_a_comment_inside_the_edit():
    original = "a:\n- 1\n# note\n- 2\n"
    span = config_edit._Replacement(3, len(original), "- 2\n")
    with pytest.raises(ConfigEditRefused):
        config_edit._verify(PATH, original, "a:\n- 2\n", [span], set(),
                            {"a": [2]}, instruction="x")


def test_the_verifier_refuses_a_change_of_meaning():
    original = "a: 1\n"
    span = config_edit._Replacement(3, 4, "2")
    with pytest.raises(ConfigEditRefused):
        config_edit._verify(PATH, original, "a: 2\n", [span], set(), {"a": 1},
                            instruction="x")


# ── lists ────────────────────────────────────────────────────────────────────

COMMENTED_LIST = """\
taxonomy:
  extends:
    - a  # the first
    # why b comes next
    - b  # the second
  # after the list
  path: t
"""


def test_adding_to_a_block_list_inserts_one_line_after_its_predecessor():
    after = edit(COMMENTED_LIST, SetList("taxonomy", "extends", ("a", "b", "c")))
    assert_only_added(COMMENTED_LIST, after, "    - c\n")
    assert after.index("- c") < after.index("# after the list")


def test_removing_from_a_block_list_deletes_only_that_line():
    after = edit(COMMENTED_LIST, SetList("taxonomy", "extends", ("b",)))
    assert_only_removed(COMMENTED_LIST, after, "    - a  # the first\n")


def test_a_sorted_insert_lands_between_its_neighbours():
    text = "work:\n  tags:\n  - alpha  # first\n  - gamma\n"
    after = edit(text, SetList("work", "tags", ("alpha", "beta", "gamma")))
    assert after == "work:\n  tags:\n  - alpha  # first\n  - beta\n  - gamma\n"


def test_an_insert_before_the_first_item_uses_its_dash_column():
    text = "work:\n    tags:\n        - m\n"
    after = edit(text, SetList("work", "tags", ("a", "m")))
    assert after == "work:\n    tags:\n        - a\n        - m\n"


def test_a_flow_list_stays_a_flow_list_on_its_line():
    text = "work:\n  tags: [alpha, gamma]  # registered\n"
    assert edit(text, SetList("work", "tags", ("alpha", "beta", "gamma"))) \
        == "work:\n  tags: [alpha, beta, gamma]  # registered\n"
    assert edit(text, SetList("work", "tags", ("gamma",))) \
        == "work:\n  tags: [gamma]  # registered\n"


def test_emptying_a_list_writes_an_empty_flow_list():
    text = "work:\n  tags:\n  - a\n  path: w\n"
    assert edit(text, SetList("work", "tags", ())) == "work:\n  tags: []\n  path: w\n"


def test_a_reordered_list_without_comments_is_replaced_whole():
    text = "id: n\nwork:\n  tags:\n  - b\n  - a\n  path: w\n"
    after = edit(text, SetList("work", "tags", ("a", "b", "c")))
    assert after == "id: n\nwork:\n  tags:\n  - a\n  - b\n  - c\n  path: w\n"


def test_a_reordered_list_with_a_comment_is_refused():
    text = "work:\n  tags:\n  - b  # keep\n  - a\n"
    refused(text, SetList("work", "tags", ("a", "b", "c")))


def test_adding_an_item_that_is_already_there_changes_nothing():
    assert edit(COMMENTED_LIST, SetList("taxonomy", "extends", ("a", "b"))) is None


def test_a_comment_line_straight_after_the_list_survives_add_and_remove():
    text = "work:\n  tags:\n  - a\n  # end of tags\nother: 1\n"
    assert "  # end of tags\n" in edit(text, SetList("work", "tags", ("a", "b")))
    assert "  # end of tags\n" in edit(text, SetList("work", "tags", ()))


def test_a_multi_line_flow_list_with_a_comment_is_refused():
    text = "work:\n  tags: [a,  # first\n    b]\n"
    refused(text, SetList("work", "tags", ("a", "b", "c")))


# ── equivalence with the whole-file writer this replaced ─────────────────────

def old_writer(mapping: dict, edit) -> dict:
    """What each writer's own dict logic produced before, round-tripped through
    `yaml.safe_dump` as it used to be — a copy of that logic, kept here as the
    reference rather than imported, because the code it copies is gone."""
    config = dict(mapping)
    if isinstance(edit, SetId):
        return yaml.safe_load(yaml.safe_dump({"id": edit.value, **config}))
    section = config.get(edit.section)
    section = dict(section) if isinstance(section, dict) else {}
    if isinstance(edit, Remove):                           # _persist_extends([])
        section.pop(edit.key, None)
    elif isinstance(edit, SetList):                        # extends / tags
        section[edit.key] = list(edit.values)
    else:                                                  # init's path
        section = {**section, edit.key: edit.value}
    if section:
        config[edit.section] = section
    else:
        config.pop(edit.section, None)
    return yaml.safe_load(yaml.safe_dump(config, sort_keys=False))


SHAPES = [
    "id: n\n",
    "# only a comment\n",
    "id: n\ntaxonomy:\n  extends:\n  - a\n  - b\nwork:\n  tags: [a, c]\n",
    "id: n\ntaxonomy:\n    path: t  # c\n    extends: [a, b]\nwork:\n    tags:\n        - a\n        - c\n",
    "id: n\r\ntaxonomy:\r\n  extends:\r\n  - a\r\n  - b\r\nwork:\r\n  path: w\r\n",
    "id: n\ntaxonomy:\n  # stub\nwork:\ncapabilities: ~\n",
    "id: n\ntaxonomy:\n  extends: # later\n  path: t\nwork:\n  tags: []\n",
]

EDITS = [
    SetList("taxonomy", "extends", ("a", "b", "c")),
    SetList("taxonomy", "extends", ("b",)),
    Remove("taxonomy", "extends"),
    SetList("work", "tags", ("a", "b", "c")),
    SetList("work", "tags", ()),
    SetScalar("work", "path", "planning/work"),
    SetScalar("capabilities", "path", "docs/caps"),
]


@pytest.mark.parametrize("text", SHAPES)
@pytest.mark.parametrize("change", EDITS, ids=repr)
def test_the_result_means_what_the_whole_file_writer_produced(text, change):
    mapping = yaml.safe_load(text) or {}
    if isinstance(change, Remove) and change.key not in (mapping.get(change.section) or {}):
        pytest.skip("extends rm refuses an id that is not there before writing")
    after = edit(text, change)
    assert (yaml.safe_load(after if after is not None else text) or {}) == old_writer(mapping, change)


@pytest.mark.parametrize("text", ["# only a comment\n", "work:\n  tags: [a]  # c\n",
                                  "\ufeff# header\nwork: {}\n"])
def test_a_backfilled_id_means_what_the_whole_file_writer_produced(text):
    mapping = yaml.safe_load(text) or {}
    assert yaml.safe_load(edit(text, SetId("p"))) == old_writer(mapping, SetId("p"))


# ── fixes from review and verification ───────────────────────────────────────

@pytest.mark.parametrize("text", ["---\n", "~\n", "# note\n---\n", "--- ~\n"])
def test_a_document_that_is_only_null_is_edited_not_refused(text):
    after = edit(text, SetId("p"), SetScalar("work", "path", "w"))
    assert yaml.safe_load(after) == {"id": "p", "work": {"path": "w"}}
    if "#" in text:
        assert after.startswith("# note\n")


def test_removing_the_only_key_of_the_only_section_leaves_an_empty_file():
    assert edit("taxonomy:\n  extends: [a]\n", Remove("taxonomy", "extends")) == ""


def test_removing_an_aliased_anchor_says_to_deal_with_the_alias_first():
    text = "taxonomy:\n  extends: &ids [a, b]\ncapabilities:\n  extends: *ids\n"
    message = refused(text, SetList("taxonomy", "extends", ("b",)))
    assert "alias" in message.split("formatting", 1)[1]
    assert "set `extends:" not in message


def test_an_empty_brace_section_takes_a_new_key():
    assert edit("work: {}  # nothing yet\n", SetList("work", "tags", ("a",))) \
        == "work:  # nothing yet\n  tags:\n    - a\n"


def test_a_document_end_marker_followed_by_a_comment_still_takes_a_section():
    text = "id: a\n...\n# trailing note\n\n"
    assert edit(text, SetScalar("work", "path", "w")) \
        == "id: a\nwork:\n  path: w\n...\n# trailing note\n\n"


def test_two_appends_to_a_file_without_a_final_break_leave_no_blank_line():
    after = edit("id: a", SetScalar("work", "path", "w"), SetScalar("taxonomy", "path", "t"))
    assert after == "id: a\nwork:\n  path: w\ntaxonomy:\n  path: t\n"


# -- a leading `inherit: true` entry (TCW-109 Design 6.2) ----------------------------


def test_a_new_list_with_inherit_writes_the_entry_first_in_a_block():
    before = "id: app\nwork:\n  backend: filesystem\n"
    after = edit(before, SetList("work", "tags", ("z",), inherit=True))
    assert_only_added(before, after, "  tags:\n", "    - inherit: true\n", "    - z\n")
    assert yaml.safe_load(after)["work"]["tags"] == [{"inherit": True}, "z"]


def test_a_flow_list_with_inherit_keeps_the_entry_first():
    before = "work:\n  tags: [a]\n"
    after = edit(before, SetList("work", "tags", ("a", "z"), inherit=True))
    assert after == "work:\n  tags: [{inherit: true}, a, z]\n"


def test_adding_to_a_block_list_that_starts_with_inherit_adds_one_line():
    before = "work:\n  tags:\n  - inherit: true\n  - a\n"
    after = edit(before, SetList("work", "tags", ("a", "y"), inherit=True))
    assert_only_added(before, after, "  - y\n")


def test_removing_from_a_list_that_starts_with_inherit_keeps_the_entry():
    before = "work:\n  tags:\n  - inherit: true\n  - z\n"
    after = edit(before, SetList("work", "tags", (), inherit=True))
    assert_only_removed(before, after, "  - z\n")


def test_a_flow_list_starting_with_inherit_keeps_its_spelling():
    before = "work:\n  tags: [{inherit: true}, a]\n"
    after = edit(before, SetList("work", "tags", ("a", "b"), inherit=True))
    assert after == "work:\n  tags: [{inherit: true}, a, b]\n"


@pytest.mark.parametrize("text", [
    "work:\n  tags:\n  - a\n  - inherit: true\n",
    "work:\n  tags:\n  - {when: x}\n  - a\n",
    "work:\n  tags:\n  - inherit: false\n  - a\n",
])
def test_any_other_entry_that_is_not_plain_is_still_refused(text):
    with pytest.raises(ConfigEditRefused, match="something other than plain values"):
        edit(text, SetList("work", "tags", ("a", "b"), inherit=True))


def test_intended_puts_the_entry_first():
    assert config_edit.intended({}, [SetList("work", "tags", ("z",), inherit=True)]) == {
        "work": {"tags": [{"inherit": True}, "z"]}}


# ── key paths of any depth, whole top-level blocks, the version line (TCW-116) ──

from tcw.store.config_edit import (  # noqa: E402
    BlockComments, RemoveTop, RenameKey, SetTop, block_comments)

NESTED = """\
work:
  stages:
    spec:
      prompt: &first
      - blob: one
        when:
          old_key:
          - bug
      - blob: two
    plan:
      prompt: *first
"""


def test_a_key_is_renamed_at_any_depth_through_list_indexes():
    after = edit(NESTED, RenameKey(("work", "stages", "spec", "prompt", 0, "when",
                                    "old_key"), "new-key"))
    assert after == NESTED.replace("old_key:", "new-key:")
    data = yaml.safe_load(after)
    assert data["work"]["stages"]["plan"]["prompt"][0]["when"] == {"new-key": ["bug"]}


def test_a_key_reached_through_an_alias_is_renamed_once():
    one = RenameKey(("work", "stages", "spec", "prompt", 0, "when", "old_key"), "new-key")
    two = RenameKey(("work", "stages", "plan", "prompt", 0, "when", "old_key"), "new-key")
    assert edit(NESTED, one, two) == NESTED.replace("old_key:", "new-key:")


def test_a_key_not_written_is_refused_and_one_already_renamed_is_nothing():
    with pytest.raises(ConfigEditRefused):
        edit(NESTED, RenameKey(("work", "nothing"), "x"))
    done = NESTED.replace("old_key:", "new-key:")
    assert edit(done, RenameKey(("work", "stages", "spec", "prompt", 0, "when",
                                 "old_key"), "new-key")) is None


BLOCK = """\
id: x1
# who we read from
links:
  # the parent
  parent:
    base: ../base
work:
  backend: filesystem
"""


def test_a_top_level_block_is_removed_and_its_comments_reported():
    dropped: list[str] = []
    after = edit_text(PATH, BLOCK, [RemoveTop("links")], dropped=dropped)
    assert after == "id: x1\n# who we read from\nwork:\n  backend: filesystem\n"
    assert dropped == ["# the parent"]


def test_a_removed_block_defining_an_anchor_used_outside_it_is_refused():
    text = "id: x1\nlinks:\n  parent: &p ../base\nwork:\n  path: *p\n"
    with pytest.raises(ConfigEditRefused, match="anchor"):
        edit(text, RemoveTop("links"))
    inside = "id: x1\nlinks:\n  parent: &p ../base\n  again: *p\nwork: {}\n"
    assert edit(inside, RemoveTop("links")) == "id: x1\nwork: {}\n"


def test_a_scalar_top_level_key_is_removed():
    assert edit("id: x1\nname: N\n", RemoveTop("id")) == "name: N\n"


def test_a_list_of_mappings_is_appended_in_tcws_usual_style():
    after = edit(BLOCK, SetTop("parents", [{"id": "core", "inherit": ["taxonomy"]}]))
    assert_only_added(BLOCK, after, "parents:\n", "- id: core\n", "  inherit:\n",
                      "  - taxonomy\n")
    assert yaml.safe_load(after)["parents"] == [{"id": "core", "inherit": ["taxonomy"]}]


def test_a_top_level_key_goes_after_the_one_named():
    text = "tcw-version: 4.0.0\nname: Line\nkind: Vocabulary\n"
    after = edit(text, SetTop("parent", "app.taxonomy/invoice", after="name"))
    assert after == ("tcw-version: 4.0.0\nname: Line\nparent: app.taxonomy/invoice\n"
                     "kind: Vocabulary\n")
    last = edit("kind: Vocabulary", SetTop("parent", "app.taxonomy/invoice", after="name"))
    assert last == "kind: Vocabulary\nparent: app.taxonomy/invoice\n"


def test_a_value_of_any_depth_is_checked():
    after = edit(BLOCK, SetTop("children", [{"id": "kid", "deep": {"a": [1, {"b": 2}]}}]))
    assert yaml.safe_load(after)["children"][0]["deep"] == {"a": [1, {"b": 2}]}


def test_versioned_puts_the_version_line_first_and_keeps_every_other_byte():
    text = "# a comment\r\nid: x1\r\n"
    after = edit_text(PATH, text, [], versioned=True)
    assert after == version_line().replace("\n", "\r\n") + text
    assert edit_text(PATH, after, [], versioned=True) is None
    assert edit_text(PATH, "", [], versioned=True) == version_line()
    bom = "﻿id: x1\n"
    assert edit_text(PATH, bom, [], versioned=True) == "﻿" + version_line() + "id: x1\n"


def test_versioned_with_a_rename_in_one_edit():
    after = edit_text(PATH, NESTED, [RenameKey(("work", "stages", "spec", "prompt", 0,
                                                "when", "old_key"), "new-key")],
                      versioned=True)
    assert after == version_line() + NESTED.replace("old_key:", "new-key:")


FROZEN = Path(__file__).parent / "migrate" / "data" / "repo-tcw-config-3x.yaml"


def test_a_rename_deep_in_this_repositorys_own_configuration_changes_only_the_key():
    """On the frozen copy of this repository's 3.x configuration (TCW-116
    Decided 20): the spec stage's sixth prompt entry, the one with `when`."""
    text = config_edit.read_text(FROZEN)
    path = ("work", "stages", "spec", "prompt", 5, "when", "not_tags")
    after = edit(text, RenameKey(path, "not-tags"))
    assert after == text.replace("not_tags:", "not-tags:")
    before, now = yaml.safe_load(text), yaml.safe_load(after)
    stages, renamed = before["work"]["stages"], now["work"]["stages"]
    for stage in ("plan", "implement", "review", "qa", "completed"):
        assert renamed[stage] == stages[stage]           # *pull-text, *commit-after-move
    assert renamed["qa"]["prompt"] == stages["request"]["prompt"]   # *pull-first


# -- comments of a block that is taken apart (TCW-163) --

COMMENTED = """\
id: x1

# who we read from,
# and who reads us
links:
  # dropped: on the group
  parent:  # dropped: on its line
    # the base
    # of it all
    base: ../base  # fetched daily
    far:
      # inside
      locator: ../far  # its place

    # after an empty line
    near: ../near
  children:
    kid: kid
  upstream:
    base: ../again  # named twice
    # after the last entry
work:
  backend: filesystem  # not ours
"""


def test_the_comments_of_a_block_belong_to_its_entries():
    found = block_comments(COMMENTED, "links")
    assert found.lead == ("# who we read from,", "# and who reads us")
    assert found.entries == {
        ("parent", "base"): ("# the base", "# of it all", "# fetched daily"),
        ("parent", "far"): ("# inside", "# its place"),
        ("parent", "near"): ("# after an empty line",),
        ("upstream", "base"): ("# named twice", "# after the last entry")}


@pytest.mark.parametrize("text, expected", [
    # Any `#` in a comment is part of it.
    ("  up:\n    # a: ../a  # moved # away\n    b: ../b\n", {("up", "b"): ("# a: ../a  # moved # away",)}),
    # Indented deeper than the entry before it, so about that one.
    ("  up:\n    a:\n      at: ../a\n      # inside a\n    # above b\n    b: ../b\n",
     {("up", "a"): ("# inside a",), ("up", "b"): ("# above b",)}),
    # At the end of a group: the last entry's, unless it is about the next group.
    ("  up:\n    a: ../a\n    # after a\n  # on down\n  down:\n    b: b\n",
     {("up", "a"): ("# after a",)}),
    # One entry in two groups.
    ("  up:\n    a: ../a  # one\n  down:\n    a: ../a  # two\n",
     {("up", "a"): ("# one",), ("down", "a"): ("# two",)}),
])
def test_whose_comment_it_is(text, expected):
    assert block_comments("id: x1\nlinks:\n" + text, "links").entries == expected


def test_an_indented_comment_above_a_block_is_the_block_aboves():
    text = "id: x1\nwork:\n  tags:\n  - bug\n  # - chore  (not yet)\n%slinks: {}\n"
    assert block_comments(text % "", "links").lead == ()
    assert block_comments(text % "# ours\n", "links").lead == ("# ours",)
    assert edit_text(PATH, text % "", [RemoveTop("links", comments=True)]) == \
        (text % "").replace("links: {}\n", "")


def test_an_indented_comment_after_a_block_goes_with_it():
    """Left behind, it would become a part of the text above."""
    text = "id: x1\nnotes: |\n  text\n# lead\nlinks:\n  # after\n\n  # and after\n%s"
    for rest in ("", "# not ours\n", "work: {}\n"):
        dropped: list[str] = []
        assert edit_text(PATH, text % rest, [RemoveTop("links", comments=True)],
                         dropped=dropped) == "id: x1\nnotes: |\n  text\n" + rest
        assert dropped == ["# lead", "# after", "# and after"]


def test_the_comments_of_a_list_that_changes_nothing_are_dropped():
    text = "id: x1\nparents:\n- a\n# lead\nlinks:\n  up:\n    a: ../a  # mine\n"
    dropped: list[str] = []
    after = edit_text(PATH, text, [RemoveTop("links", comments=True),
                                   SetTop("parents", ["a"], "id", ("# lead",), (("# mine",),))],
                      dropped=dropped)
    assert (after, dropped) == ("id: x1\nparents:\n- a\n", ["# lead", "# mine"])


@pytest.mark.parametrize("text", [
    "# about the file\nlinks:\n  parent:\n    a: ../a\n",
    "id: x1\n# not directly above\n\nlinks:\n  parent:\n    a: ../a\n",
    "id: x1  # on another key's line\nlinks:\n  parent:\n    a: ../a\n",
    "id: x1\nlinks: {parent: {a: ../a}}  # one line\n",
    "id: x1\nlinks:\n  parent: {a: ../a}  # one line\n",
    "id: x1\nlinks:\n", "id: x1\n", "{id: x1}\n", None])
def test_a_comment_that_belongs_to_no_entry_is_not_claimed(text):
    assert block_comments(text, "links") == BlockComments()


def test_an_entry_whose_value_is_an_alias_ends_at_its_own_line():
    text = ("id: x1\nwhere: &w ../a\nlinks:\n  parent:\n    a: *w  # one\n"
            "    b: ../b  # two\n")
    assert block_comments(text, "links").entries == {
        ("parent", "a"): ("# one",), ("parent", "b"): ("# two",)}


def test_the_entries_of_a_group_in_braces_have_their_comments_too():
    text = ("id: x1\nlinks:\n  parent: {  # on the group\n    a: ../a,  # one\n"
            "    b: ../b  # two\n  }\n")
    assert block_comments(text, "links").entries == {
        ("parent", "a"): ("# one",), ("parent", "b"): ("# two",)}


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_the_comments_are_written_again_above_what_they_are_about(newline):
    text = COMMENTED.replace("\n", newline)
    found, dropped = block_comments(text, "links"), []
    after = edit_text(PATH, text, [
        RemoveTop("links", comments=True),
        SetTop("parents", [{"id": "base", "inherit": ["taxonomy"]}, "far"], "id", found.lead,
               (found.entries["parent", "base"] + found.entries["upstream", "base"],
                found.entries["parent", "far"])),
        SetTop("children", ["kid"], "parents")], dropped=dropped)
    assert after == """\
id: x1
# who we read from,
# and who reads us
parents:
# the base
# of it all
# fetched daily
# named twice
# after the last entry
- id: base
  inherit:
  - taxonomy
# inside
# its place
- far

work:
  backend: filesystem  # not ours
children:
- kid
""".replace("\n", newline)
    assert dropped == ["# dropped: on the group", "# dropped: on its line",
                       "# after an empty line"]


def test_a_comment_written_once_again_is_dropped_once():
    """The same words twice, and only one of them kept."""
    text = "id: x1\nlinks:\n  up:\n    a: ../a  # same\n    b: ../b  # same\n"
    dropped: list[str] = []
    edit_text(PATH, text, [RemoveTop("links"), SetTop("parents", ["a"], "id", (), (("# same",),))],
              dropped=dropped)
    assert dropped == ["# same"]


def test_a_list_without_comments_is_written_as_before():
    value = [{"id": "core", "inherit": ["taxonomy"]}, "base"]
    assert edit(BLOCK, SetTop("parents", value, "id", (), ((), ()))) == \
        edit(BLOCK, SetTop("parents", value, "id"))


def test_the_lines_above_a_block_stay_when_not_asked_for():
    assert "# who we read from\n" in edit(BLOCK, RemoveTop("links"))
    assert "# who we read from\n" not in edit(BLOCK, RemoveTop("links", comments=True))
