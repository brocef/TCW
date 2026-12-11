# TCW examples

Each folder here is a small, complete set of TCW projects that you can read
and run `tcw` against. The tests in `tests/test_examples.py` run `tcw` on every
one of them, so what the READMEs show is what the current `tcw` does.

## Before you run anything

**Run `tcw` only inside a project folder**, such as
`examples/unary/bookshelf`, or point at one with `tcw -C`, as in
`tcw -C examples/unary/bookshelf validate` run from the repository root.
`examples/` and the setup folders under it (`unary/`, `simple-inheritance/`,
`complex/` and `complex/libraries/`) are not TCW projects. A `tcw` command run
in one of them looks upward for the nearest project and finds the TCW
repository's own, which keeps its work items in Jira. A writing command such
as `tcw work new` typed there could create a real ticket.

**Commands that write change the checked-in files.** Reading commands
(`list`, `show`, `validate` and the like) change nothing. To try a writing
command, copy the setup somewhere else first and run it in the copy, or
afterwards put the example back with `git checkout -- examples/` and remove
any new files that `git status` lists.

## The setups

[`unary/`](unary/README.md) is one project, `bookshelf`, with no parents and
no children: the most common way TCW is used. It shows the taxonomy and
capabilities, work items at every stage, the text and hooks bound to stages,
tags, documentation entries, hook limits, personal configuration, and the
commands that rename, move, discard and reopen.

[`simple-inheritance/`](simple-inheritance/README.md) is a parent, `recipes`,
and one child, `recipes-mobile`, side by side. The child inherits the
parent's taxonomy, capabilities and tags, overrides a few of them, attaches
its own documents to an inherited capability, and turns off a stage.

[`complex/`](complex/README.md) is a family of five projects laid out like a
monorepo: `company` at the top; `payments`, a library kept under
`libraries/`; `shop`, with two parents; and `shop-web` and `shop-mobile`, its
children. It shows three levels of parents, a project with two parents,
manifests and the `TCW_PROJECT_<ID>` variable for finding projects, what each
parent link passes down, work items that refer to another project's, and the
layout that keeps a record's fields in its `description.md`. It has two
manifests, in `shop` and in `libraries/payments`.

## Things that hold for every setup

**Only tags pass down a parent link.** Of a project's configuration, only
`work.tags` and `work.jira` are inherited from its parents. Stages, hooks,
procedures and documentation entries are each project's own.

**No hook runs git.** A hook runs inside the project's folder, which here is
inside the TCW repository, so a hook that committed would write to TCW's own
history. For a hook that commits each item after it moves, see "Example:
keeping git in step with each stage change" in
[`docs/guide/configuration.md`](../docs/guide/configuration.md).
