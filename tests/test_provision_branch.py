"""`tcw project provision --branch` and `--try-branch` (TCW-189). Every remote
is a bare repository in the test's own folder."""

from __future__ import annotations

import shutil

import pytest

from tcw.output import path_text
from tests.provision_support import (make_remote, project_files, real_git,
                                     stand_in_git, version_line)  # noqa: F401
from tests.test_project_provision import app_project, provision, staging_left
from tests.test_project_files_cli import tcw


def branch_with(tmp_path, name: str, branch: str, files: dict) -> None:
    """A branch of the remote `make_remote` made, one commit ahead of it."""
    work = tmp_path / "remote-work" / name
    real_git(work, "checkout", "-q", "-b", branch)
    for relative, content in files.items():
        (work / relative).parent.mkdir(parents=True, exist_ok=True)
        (work / relative).write_text(content)
    real_git(work, "add", "-A")
    real_git(work, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", branch)
    real_git(work, "push", "-q", str(tmp_path / "remotes" / f"{name}.git"), branch)


def head(folder) -> str:
    return real_git(folder, "rev-parse", "--abbrev-ref", "HEAD").strip()


TERM = {"docs/taxonomy/new-term/tcw-taxonomy.yaml": version_line() + "name: New term\n",
        "docs/taxonomy/new-term/description.md": "A new term.\n"}


@pytest.fixture
def lib(tmp_path):
    """`app`, whose parent `lib` is in a repository with a second branch,
    `feat/x`, that alone has the term `new-term`."""
    remote = make_remote(tmp_path, "lib", project_files("lib"))
    branch_with(tmp_path, "lib", "feat/x", TERM)
    app = app_project(tmp_path, parents=["lib"],
                      manifest={"lib": {"path": "../lib", "repository": f"{remote}#main"}})
    term = app / "docs/taxonomy/ours"
    term.mkdir(parents=True)
    (term / "tcw-taxonomy.yaml").write_text(version_line() + "name: Ours\n")
    (term / "description.md").write_text("See [it](tcw://lib.taxonomy/new-term).\n")
    return app, remote


def test_a_branch_for_one_project(lib, tmp_path):
    app, _ = lib
    assert provision(app).code == 0
    assert head(tmp_path / "lib") == "main"
    missing = tcw(app, "validate")
    assert missing.code == 1 and "no taxonomy entry lib.taxonomy/new-term" in \
        missing.out + missing.err, missing
    shutil.rmtree(tmp_path / "lib")
    done = provision(app, "--branch", "lib=feat/x")
    assert done.code == 0, done
    assert " at feat/x → " in done.err
    assert head(tmp_path / "lib") == "feat/x"
    assert tcw(app, "validate").code == 0


def test_a_branch_the_repository_has_not(lib, tmp_path):
    app, remote = lib
    # A tag is no branch, though `git clone --branch` would take one.
    real_git(remote, "tag", "v1", "main")
    for name in ("nosuch", "v1", "feat"):
        done = provision(app, "--branch", f"lib={name}")
        assert done.code == 1, done
        assert f"has no branch '{name}'" in done.err and remote.name in done.err
        assert not (tmp_path / "lib").exists()
    assert staging_left(tmp_path) == []


def test_a_branch_where_there_is_one(lib, tmp_path):
    _, remote = lib
    other = make_remote(tmp_path, "other", project_files("other"))
    web = app_project(tmp_path, name="web", parents=["lib", "other"], manifest={
        "lib": {"path": "../lib", "repository": f"{remote}#main"},
        "other": {"path": "../other", "repository": f"{other}#main"}})
    done = provision(web, "--try-branch", "feat/x")
    assert done.code == 0, done
    assert head(tmp_path / "lib") == "feat/x"
    assert head(tmp_path / "other") == "main"


def test_an_empty_branch_to_try_is_none(lib, tmp_path):
    app, _ = lib
    done = provision(app, "--try-branch", "")
    assert done.code == 0, done
    assert "asking" not in done.err
    assert head(tmp_path / "lib") == "main"


def test_a_repository_that_cannot_be_asked(lib, tmp_path):
    app, remote = lib
    remote.rename(remote.with_name("gone.git"))
    done = provision(app, "--try-branch", "feat/x")
    assert done.code == 1, done
    assert "could not ask" in done.err and "nothing was fetched for it" in done.err
    assert not (tmp_path / "lib").exists()


def test_a_project_that_is_here_is_not_switched(lib, tmp_path):
    app, _ = lib
    assert provision(app).code == 0
    done = provision(app, "--branch", "lib=feat/x")
    assert done.code == 1, done
    assert (f"'lib' is already on this machine at {path_text(tmp_path / 'lib')}, and TCW "
            f"does not switch it") in done.err
    assert "no store to fetch" not in done.err, "refused before the stores are looked at"
    assert head(tmp_path / "lib") == "main"
    done = provision(app, "--try-branch", "feat/x")
    assert done.code == 0, done
    assert "already on this machine, and left at the branch they are on: lib" in done.err
    assert head(tmp_path / "lib") == "main"


@pytest.fixture
def pair(tmp_path):
    """`web`, whose parents `one` and `two` are in one repository."""
    remote = make_remote(tmp_path, "pair", {**project_files("one", at="one"),
                                            **project_files("two", at="two")})
    branch_with(tmp_path, "pair", "feat/x", {"note": "x"})
    return app_project(tmp_path, name="web", parents=["one", "two"], manifest={
        name: {"path": f"../pair/{name}", "subfolder": name,
               "repository": f"{remote}#main"} for name in ("one", "two")})


def test_projects_that_share_a_clone(pair, tmp_path):
    done = provision(pair, "--branch", "one=feat/x", "--branch", "two=main")
    assert done.code == 1, done
    assert "--branch one=feat/x, --branch two=main" in done.err
    assert not (tmp_path / "pair").exists()
    # For the second alone, though the clone is made for the first; and
    # `--branch` wins over `--try-branch`.
    done = provision(pair, "--branch", "two=feat/x", "--try-branch", "nosuch")
    assert done.code == 0, done
    assert head(tmp_path / "pair") == "feat/x"


def test_a_project_found_on_the_way(lib, tmp_path):
    _, remote = lib
    middle = make_remote(tmp_path, "middle", project_files(
        "middle", parents=["lib"],
        manifest={"lib": {"path": "../lib", "repository": f"{remote}#main"}}))
    web = app_project(tmp_path, name="web", parents=["middle"],
                      manifest={"middle": {"path": "../middle", "repository": f"{middle}#main"}})
    done = provision(web, "--branch", "lib=feat/x")
    assert done.code == 0, done
    assert head(tmp_path / "middle") == "main"
    assert head(tmp_path / "lib") == "feat/x"


def test_a_project_the_run_never_met(lib, tmp_path):
    app, _ = lib
    done = provision(app, "--branch", "libb=feat/x")
    assert done.code == 1, done
    assert "this run came to no project 'libb' to fetch; check the spelling" in done.err


def test_a_project_nothing_says_how_to_fetch(tmp_path):
    app = app_project(tmp_path, parents=["lib"])
    assert provision(app).code == 0
    done = provision(app, "--branch", "lib=feat/x")
    assert done.code == 1, done


@pytest.mark.parametrize("argv", [
    ["--branch", "lib"], ["--branch", "lib="], ["--branch", "Lib_=x"],
    ["--branch", "lib=-x"], ["--try-branch=-x"],
    ["--branch", "lib=x", "--branch", "lib=y"],
    ["--component", "work", "--branch", "lib=x"],
    ["--component", "work", "--try-branch", "x"]])
def test_usage_errors(lib, tmp_path, stand_in_git, argv):
    app, _ = lib
    done = provision(app, *argv)
    assert done.code == 2, done
    assert "network call" not in done.err
    assert not (tmp_path / "lib").exists()


def test_a_dry_run_asks_nobody(lib, tmp_path, stand_in_git):
    app, _ = lib
    done = provision(app, "--dry-run", "--try-branch", "feat/x")
    assert done.code == 0, done
    assert "at feat/x if the repository has it, else at main →" in done.err
    done = provision(app, "--dry-run", "--branch", "lib=feat/x")
    assert done.code == 0, done
    assert " at feat/x → " in done.err
    assert not (tmp_path / "lib").exists()
