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

## Samples in the guides

Some command samples in the TCW [`README.md`](../README.md) and in
[`docs/guide/`](../docs/guide/) were run in these examples, and show exactly
what `tcw` printed. Each is marked by an HTML comment just before it (a blank
line between them is allowed, and is how prettier lays it out), which GitHub
does not display: `<!-- tcw-example: <folder> -->`, where
`<folder>` is the project folder under `examples/` that the sample ran in,
such as `unary/bookshelf` or `complex/shop`. A sample with no such comment is
not a recorded run: it shows how a command is written, a template of a
message, or an invented illustration.

A marked sample is a `console` block. A line starting `$ ` is a command, and
every other line is what the commands before it printed, standard output and
standard error together, in the order a terminal shows them. Each sample was
run like this:

- from a **fresh copy of its setup**: the files git lists under
  `examples/<setup>/`, copied to another folder keeping their paths, as
  `copy_setup` in `tests/test_examples.py` copies them. Each sample starts from
  its own copy, so no sample depends on another;
- starting in the named project folder, running each `$ ` line in order with
  `sh`. A `cd` line changes the folder for the lines after it. Text a command
  reads from standard input is given on the same line with `printf '...' |`;
- with personal configuration turned off (`TCW_NO_PERSONAL_CONFIG=1`) and no
  other `TCW_` variable set, and with the `tcw` of the TCW checkout the
  samples belong to.

Besides `tcw` commands, a sample may only move or copy a whole project folder
in its copy (`mkdir`, `mv`, `cp -R`), to show a project that is not on this
machine or one that two folders declare; no sample edits a file by hand.

Nothing in the output is shortened, reordered or reworded, with one
exception: where `tcw` printed an absolute folder, the folder that held the
copy's `examples/` is written `<clone>`, so a path reads
`<clone>/examples/complex/shop`. On your machine `<clone>` is the folder you
cloned TCW into. A date or time that a command wrote when it ran, such as a
new work item's folder name or a comment's time, shows the day the sample
was captured, and will differ when you run it.

`tests/test_doc_samples.py` runs every marked sample again and fails when `tcw`
prints something else. It does not compare such dates and times, nor spaces at
the end of a line. To correct a sample, run `pytest tests/test_doc_samples.py`
and replace the lines that the failure marks with `-` by those marked with `+`.

Many samples change files. Run them in a copy of the setup, as
[Before you run anything](#before-you-run-anything) says, not in your clone.
