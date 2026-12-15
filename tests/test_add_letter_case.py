"""`tcw capabilities add` and `tcw taxonomy add` under a folder spelled in
other letter case (TCW-182).

The listing decides, never the disk's own lookup, so every test here gives
the same answer on a disk that ignores letter case (macOS) and one that
respects it (Linux CI). None of them probes the disk or skips on either
(spec AC 10).
"""

from __future__ import annotations

import pytest

from tests.objectcli import obj, project, tcw  # noqa: F401


def tree(root):
    """Every path under the project's `docs/` folder, as a set of strings."""
    docs = root / "docs"
    return {str(p.relative_to(docs)) for p in docs.rglob("*")}


@pytest.fixture
def demo(tmp_path):
    root = project(tmp_path, "demo", work={})
    obj(root, "capabilities", "Auth", name="Auth", Status="Supported")
    return root


def refused(tcw, root, argv):
    """Run `argv` and assert it is refused with exit 3, printing nothing on
    standard output, no traceback, and writing nothing. Returns its message."""
    before = tree(root)
    result = tcw(argv, root)
    assert result.code == 3, (result.code, result.err)
    assert result.out == ""
    assert "Traceback" not in result.err
    assert tree(root) == before
    return result.err


@pytest.mark.xfail(strict=True, reason="TCW-182 step 3")
def test_ac1_a_folder_typed_in_other_case_is_refused(tcw, demo):
    err = refused(tcw, demo, ["capabilities", "add", "auth/login", "--status", "Supported"])
    assert "'auth' in auth/login is spelled Auth here" in err
    assert "give it as Auth" in err


@pytest.mark.xfail(strict=True, reason="TCW-182 step 3")
def test_ac2_a_whole_name_in_other_case_is_refused(tcw, demo):
    err = refused(tcw, demo, ["capabilities", "add", "AUTH", "--status", "Supported"])
    assert "'AUTH'" in err and "Auth" in err
    assert "differs only in letter case" in err


@pytest.mark.xfail(strict=True, reason="TCW-182 step 3")
def test_ac3_a_last_part_under_a_parent_in_other_case_is_refused(tcw, demo):
    obj(demo, "capabilities", "Auth/login", name="Login", Status="Supported",
        parent="demo.capabilities/Auth")
    err = refused(tcw, demo, ["capabilities", "add", "Login", "--parent", "Auth",
                              "--status", "Supported"])
    assert "'Login'" in err and "login" in err
    assert "differs only in letter case" in err


@pytest.mark.xfail(strict=True, reason="TCW-182 step 3")
def test_ac4_an_organising_folder_in_other_case_is_refused(tcw, demo):
    (demo / "docs/capabilities/Billing").mkdir()
    err = refused(tcw, demo, ["capabilities", "add", "billing/pay", "--status", "Supported"])
    assert "'billing' in billing/pay is spelled Billing here" in err


@pytest.mark.xfail(strict=True, reason="TCW-182 step 3")
def test_ac5_a_file_where_a_folder_would_go_is_refused(tcw, demo):
    (demo / "docs/capabilities/notes").write_text("notes\n")
    err = refused(tcw, demo, ["capabilities", "add", "notes/x", "--status", "Supported"])
    assert "'notes' in notes/x is a file here" in err


def test_ac6_the_spelling_on_disk_is_accepted(tcw, demo):
    result = tcw(["capabilities", "add", "Auth/login", "--status", "Supported"], demo)
    assert result.code == 0, result.err
    assert result.out.strip() == "demo.capabilities/Auth/login"
    assert tcw(["capabilities", "show", "Auth/login"], demo).code == 0
    err = refused(tcw, demo, ["capabilities", "add", "Auth", "--status", "Supported"])
    assert "capability already exists: Auth" in err


@pytest.mark.xfail(strict=True, reason="TCW-182 step 3")
def test_ac7_a_term_beside_a_folder_in_other_case_is_refused(tcw, demo):
    (demo / "docs/taxonomy/Refunds").mkdir(parents=True)
    err = refused(tcw, demo, ["taxonomy", "add", "refunds"])
    assert "'refunds'" in err and "Refunds" in err
    assert "differs only in letter case" in err


@pytest.mark.xfail(strict=True, reason="TCW-182 step 3")
def test_the_walk_covers_the_folders_of_the_parent(tcw, demo):
    # The path checked is the whole path `add` would write, after `--parent`
    # places it inside the parent's folder (plan step 3). A walk of only the
    # part typed, `x`, from the store's root would find nothing there.
    (demo / "docs/capabilities/Auth/X").mkdir()
    err = refused(tcw, demo, ["capabilities", "add", "x", "--parent", "Auth",
                              "--status", "Supported"])
    assert "'x' in Auth/x differs only in letter case from X here" in err
