As a user, I run `tcw validate` to check the current project: its
`.tcw/tcw-config.yaml`, its connections to other projects, the YAML and `tcw://` links
in its stores, its taxonomy and capabilities ledgers, and its work items. It checks this
project only; a reference into another project is checked by resolving it. It
takes no path, and nothing it does reaches the network.

**Findings are the product, so they go to standard output**, one per line, as
`<severity>: <where>: <message>`, where `<where>` is a file (with `:<line>` when
known) or an item slug. A clean run prints nothing on standard output. Standard
error carries a closing count, such as `2 errors, 1 warning, 0 unresolved`, and
notes such as a `TCW_PROJECT_<ID>` override in effect.

**Each check is named with its result.** Before the count, standard error has
one line for each check the project has use for (`configuration`, `projects`,
`stores`, `files`, `links`, `taxonomy`, `capabilities`, `work`, and `jira` where
its work is kept there): `pass`, `fail`, or `skip` with the reason. A check that did not
run, or could not finish, is `skip` and never `pass`. What it found is counted on
its line.

**A script can let dangling links pass.** `--allow dangling-links` exits 0 when
every error is a `tcw://` link to something that does not exist. They are still
printed. Any other error still exits 1. A single link can be marked instead (see
[Mark a link as known to be
missing](tcw://tcw.capabilities/cli/mark-a-link-as-known-to-be-missing)).

There are three severities, and only one fails the run:

- `error` — malformed YAML, which includes a value that cannot exist, such as
  the date `2026-13-45`, at its file and line, a broken `tcw://` link in any form Markdown has for one, a `tcw-work-item.yaml` that cannot be
  read, a taxonomy or capabilities problem (including a capability that
  still carries the retired `Planning doc` or `Tracker` field), or a
  configuration problem in any layer — `.tcw/tcw-config.yaml`, the user-wide
  file or `.tcw/tcw-config.local.yaml` — named by its file and key. That
  includes a `.tcw/` file whose `tcw-version` is missing, is not a version
  written as text, is older than TCW 4 or is newer than the running TCW, and
  a key or project ID that is not lowercase letters and digits joined by
  single hyphens. A problem with an override variable, `TCW_<KEY>__<PROJECT>`,
  is an error whose `<where>` is `environment` and whose message starts with
  the variable's name. Any error makes `tcw validate` exit 1, except as `--allow` says above.
- `warning` — for example a `.tcw/tcw-config.local.yaml` or
  `.tcw/tcw-manifest.local.yaml` that version control is tracking, which should
  stay personal; a committed manifest entry overridden on this machine by the
  personal manifest or a `TCW_PROJECT_<ID>`, whose problem would otherwise be
  an error; a project that only the manifests of other projects place, where two
  of them, equally near, place it at two folders that both hold it; a TCW 3.x `tcw-config.yaml` (one naming a project `id`) left at
  the root of a TCW 4 project, which is not read; a load order that no order
  can keep (see [Read a project's ancestors in one load
  order](tcw://tcw.capabilities/cli/read-ancestors-in-one-load-order)); a problem in a tag
  list or Jira setting a parent passes down, or a value a parent's
  `.tcw/tcw-config.local.yaml` may not set, at that parent's file, since it is
  that project's error and fails only its own run; two parents that do not
  inherit from each other with a taxonomy entry or capability at one path,
  until this project has a complete one of its own there; a parent or blocker
  that names no item, an item whose
  latest verdict round is invalid, or a stage ahead of its artifacts. The run
  still exits 0.
- `unresolved` — something declared that cannot be checked from here: a project
  that is not on this machine, a reference into one, or a store kept in a
  repository that has not been fetched, and a reference into that store. The run
  still exits 0. A repository that has been fetched and does not hold the folder
  its `path` names is an error.

**Connections between projects.** Missing or invalid IDs, a malformed
`parents:` or `children:` entry, a project named both as a parent and as a
child, a manifest entry placing a folder that holds another project or none,
one ID found in two folders, a listed child that does not name this project
among its parents, and a loop of parents are errors, with guidance on how to
fix them. The TCW 3 `projects:` key is an error saying to name parents under
`parents:` and children under `children:`. Every entry of this project's two
manifests is checked, whether or not a link names it: an entry whose folder is
not here, or is empty, is `unresolved`, and one whose folder is wrong is an
error. A project not on this machine is reported with where its manifest entry
places it and, when the entry gives a repository, the command that fetches it,
`tcw project provision <id>` (see [Fetch a project that is not on this
machine](tcw://tcw.capabilities/cli/fetch-a-project-that-is-not-on-this-machine)).

A parent, a project further up, or a listed child that is not on this machine
is one `unresolved` finding saying what could not be checked: what it passes
down to this project, or that it names its parent back. So is a parent whose
own `parents:` cannot be read, or still holds the 3.x `projects:` key: its
problem is its own, and this project's run goes on. When a taxonomy or
capabilities check stops at such a project, the same finding adds that the
taxonomy or capabilities inherited from it could not be checked; and when a
setting the project inherits could have come from it, that `the configuration
inherited from it` could not be checked, and the checks needing that setting
are skipped.
The key 2.x used before `projects` was named is an error naming
`docs/upgrading/migration-guide-2.8-to-3.0.0.md`. A connected project still in the TCW
3.x layout, or whose `.tcw/tcw-config.yaml` records a version this TCW cannot
read, is an error on that connection naming what to do (converting it to TCW 4, or an
upgrade), and that project is not read. In a 3.x project itself, `tcw validate`
refuses like every other command.

**Stores.** Validation tells a store's three failure modes apart: a
`<component>.path` that is simply wrong, a store declared in another repository
but not yet provisioned here (naming the declared remote and the command that
fetches that store, `tcw project provision --component <axis>`),
and a malformed `repository` block (naming the configuration key). The second is
`unresolved`, since nothing is wrong and a fresh clone is in that state; the
other two are errors. The last is
reported even when no local store can be opened to report it through. A store
that cannot be opened is one finding beside the others rather than the end of
the run, so one unprovisioned store does not hide the rest. When the taxonomy
cannot be opened, that is said once: the capabilities are checked all the same,
except the `Subject` and `Feature` that name its entries, and a note on standard
error says so. A store kept at its default `docs/<component>` that you may not
read is an error, not an absent store. So is a folder inside a store that you
may not read, unless its name starts with a dot; what it holds is then not checked. A `<component>.path`
that names a file rather than a folder, in a project that also declares a home
repository it has not obtained, is two findings, not one; a configured path that
simply does not exist stays silent when a home repository is declared, because
that is the ordinary state of a checkout holding only the code. A taxonomy or
capabilities `config.yaml` or `.config.yaml` left over from before 2.5.0 is
reported once for each store that has one.

**Work items.** Every item is checked: a `tcw-work-item.yaml` that cannot be read is an
error naming the file and the key, and the other checks still run over the items
that can be read. An item whose stage is not in the stage table, or is disabled
in this project, is reported. While an item is still being worked, its
`capabilities.yaml` is checked for paths that cannot be right. An entry there
that could not be checked because what it needs is not on this machine (its
project, the repository its ledger is kept in, or a project that ledger
inherits from, or the repository that project's ledger is kept in) is
`unresolved`; an entry that could not be checked for a
reason on this machine (a project that keeps no ledger, or a ledger that
cannot be read) is an error. So is a `capabilities-start.yaml`, the file TCW
writes beside it, that cannot be read. A work store
shared with another project in this repository, which would mix their items, is
an error.

**Jira mode.** When the project keeps its work items in Jira, plain
`tcw validate` checks only what is on this machine: each item folder's name and
`tcw-work-item.yaml`, the latest `review` round, and each folder's `capabilities.yaml`
and `capabilities-start.yaml`, each of which is an error when it cannot be read
or is malformed, whatever the item's stage, since the stage is kept in Jira. A folder for a stage Jira keeps, such as
`qa/`, is a warning that the folder is ignored, and its rounds are not read.
`tcw validate --remote` also checks the project against Jira itself — its
workflow, its fields, the stages and links of its items, and the terms and capabilities each unfinished item's `capabilities.yaml` declares, with the same severities as
in a project that keeps its items in files — and only reads; a
file already reported as malformed is not reported again. A Jira
that cannot be reached is exit 5. In a project that keeps its items in files,
`--remote` is a usage error (exit 2).

`tcw validate` also checks the form of every reference stored in an object and every `tcw://` address, and reports one still in a TCW 3.x form as needing
tcw migrate. It fails two stores that are the same folder or one inside the
other, among this project's three stores and those of every project it can
locate, and a store location that loops back to a store already followed.

`tcw validate` also reports a file or folder that does not belong in an object's folder, a folder with a reserved name, a TCW 3.x state file (which `tcw migrate` converts), a state file whose version this TCW cannot read, an `id:` that differs from its folder's name, a full identifier longer than 255 characters, and, as a warning, an object that sits in another object's folder that its `parent` does not name. It never checks the YAML files under an object's `resources/` folder, so a broken sample file there stops no other check.

A YAML file that cannot be read stops the taxonomy and capabilities checks only when it is the file of a term or a capability, this project's own or one it inherits. The run then still reports each file or folder in those stores that is in the wrong place. Any other broken file is reported and stops nothing.

**Inherited taxonomy and capabilities.** A taxonomy entry or capability of this project's own that overrides nothing must be complete — a name, a description file that may be empty, and for a capability a `Status` — and one that is not is an error, so an override whose original was moved or removed is found. Each of the project's own objects is checked as the project sees it, combined with what it inherits. An `overrides` key in a state file, and a `taxonomy:` or `capabilities:` section of this project's own `.tcw/tcw-config.yaml` that still lists projects to inherit from, are errors saying what TCW 4.0 replaced them with. When inherited content cannot be read, the checks that need it are reported as could not be checked, and the others still run. TCW no longer checks override pointers, inheritance cycles or a project ID colliding with a top-level entry.

Under `record-layout: front-matter` `tcw validate` reads each term's and capability's fields from the front matter of its `description.md`, reports front matter that does not parse, repeats a key or is not a mapping at the file and its line, checks links in the description that follows only, and reports an object kept in the other layout, a folder half converted between layouts, and `front-matter` set in a `.tcw/tcw-config.yaml` whose `tcw-version` is older than 4.3.

A key of `.tcw/tcw-config.yaml` that TCW does not know, at the top level or
directly under `taxonomy` or `capabilities`, is a warning that names the key it
may stand for. An unknown key under `work` is an error.
