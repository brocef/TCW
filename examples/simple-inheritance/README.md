# The `simple-inheritance` example: a parent and one child

This setup is two TCW projects side by side. `recipes` is a recipe book on
the web; `recipes-mobile` is its phone app, and names `recipes` as its
parent. The child reads the parent's taxonomy, capabilities and tags, changes
the few things that differ on a phone, and adds what only the phone does.

```
examples/simple-inheritance/
├── recipes/                        project `recipes`, the parent
│   ├── .tcw/tcw-config.yaml
│   ├── docs/taxonomy/              recipe, ingredient, step; feature cooking
│   ├── docs/capabilities/recipes/  view, add, scale and share a recipe
│   └── docs/work/                  one completed item
└── recipes-mobile/                 project `recipes-mobile`, the child
    ├── .tcw/tcw-config.yaml        `parents: [recipes]`
    ├── docs/taxonomy/recipe/       an override of the parent's `recipe`
    ├── docs/capabilities/          overrides, and its own `mobile/cook-offline`
    └── docs/work/                  one completed item, with no qa stage
```

## Before you run anything

**Run every command inside `examples/simple-inheritance/recipes` or
`examples/simple-inheritance/recipes-mobile`.** The folders above them,
`examples/simple-inheritance/` and `examples/`, are not TCW projects, so a
`tcw` command run there would find the TCW repository's own project instead.
Every command block below starts with the `cd` it needs, written from the
root of the TCW repository.

**Commands that write change the checked-in files.** Reading commands
(`list`, `show`, `info`, `drift`, `validate` and the like) change nothing.
Commands that write (`add`, `set`, `reset`, `rm` and the like) change files
in the example. To try them, copy the whole setup folder somewhere else
first, keeping the two projects side by side, and run them in the copy; or
afterwards put the example back with `git checkout -- examples/` and remove
any new files that `git status` lists.

To browse a project in a web page instead, `tcw serve` run in its folder
opens TCW's local web app.

**Only tags pass down a parent link.** Of the configuration, only
`work.tags` and `work.jira` are inherited. Stages, hooks, procedures and
documentation entries are each project's own, which is why `recipes-mobile`
can turn its `qa` stage off without affecting `recipes`.

## What it shows

The numbers are the rows of the feature list in the TCW-191 spec.

### 13. A parent found with no setup

`recipes-mobile/.tcw/tcw-config.yaml` names its parent with
`parents: [recipes]` and nothing else. TCW finds it by looking in the
folders next to the child, so no manifest or variable is needed. `project
info` names the parent and the load order; `--json` gives the folder it was
found in.

```sh
cd examples/simple-inheritance/recipes-mobile
tcw project info
tcw project info --json
```

Copied somewhere on its own, without `recipes` next to it, the child still
works: `tcw validate` reports the parent as unresolved and exits 0.

### 14. Inherited taxonomy and capabilities

`recipes-mobile` holds only a few records of its own, but reads all of its
parent's. A plain `list` shows the project's own; `--scope up` adds what it
inherits, each under its full identifier, such as
`recipes.capabilities/recipes/share-a-recipe`.

```sh
cd examples/simple-inheritance/recipes-mobile
tcw capabilities list
tcw capabilities list --scope up
tcw taxonomy list --scope up
```

### 15. A capability override

On a phone a cook cannot yet edit a photo, so `recipes-mobile` marks
`recipes/add-a-recipe` as `Partial` with a gap. The override was written by
`tcw capabilities set`, and holds only what differs:
`recipes-mobile/docs/capabilities/recipes/add-a-recipe/tcw-capability.yaml`.
`show` names what it overrides on its `overrides:` line.

```sh
cd examples/simple-inheritance/recipes-mobile
tcw capabilities show recipes/add-a-recipe
```

### 16. A taxonomy override

`recipes-mobile/docs/taxonomy/recipe/tcw-taxonomy.yaml` overrides the
parent's term `recipe` with one label, `shown-as: Recipe card`, and nothing
else; the name and description still come from `recipes`. It was written by
`tcw taxonomy set recipe --label "shown-as=Recipe card"`.

```sh
cd examples/simple-inheritance/recipes-mobile
tcw taxonomy show recipe
```

### 17. Documents attached before and after a description

In `recipes`, `recipes/add-a-recipe` lists `prependedDocs:
[resources/before-you-start.md]`, so its text comes before the description.
`recipes-mobile`'s override of it lists `appendedDocs:
[resources/camera.md]`, so "…or take a photo of the dish with the camera."
comes after. Each file is read from the `resources/` folder of the project
that listed it.

The parent's `recipes/view-a-recipe` lists `appendedDocs:
[resources/allergies.md]`. The child's override of it sets only `Priority`
and lists neither document list, so it keeps the parent's.

```sh
cd examples/simple-inheritance/recipes-mobile
tcw capabilities show recipes/add-a-recipe
tcw capabilities show recipes/view-a-recipe
```

### 18. Undoing an override

`capabilities reset` drops the child's override, and `taxonomy rm` removes a
taxonomy override; the parent's record shows through again. The path is then
no longer the child's own, so `show` needs `--scope up`. These write:

```sh
cd examples/simple-inheritance/recipes-mobile
tcw capabilities reset recipes/add-a-recipe
tcw capabilities show recipes/add-a-recipe --scope up
tcw taxonomy rm recipe
tcw taxonomy show recipe --scope up
```

### 19. Inherited tags

`recipes` registers the tags `feature` and `bug`. `recipes-mobile`'s
`work.tags` starts with `- inherit: true`, which takes the parent's, and adds
`offline`.

```sh
cd examples/simple-inheritance/recipes-mobile
tcw work tags list
tcw project config --origin
```

### 20. Adding a capability at an inherited path is refused

`recipes/share-a-recipe` already exists in `recipes`, so the child cannot
`add` another at that path; the refusal (exit 3) says to use `set`, which
writes an override.

```sh
cd examples/simple-inheritance/recipes-mobile
tcw capabilities add recipes/share-a-recipe "Share a recipe" --status Supported
```

### 21. Drift: inherited capabilities never ruled on

`capabilities drift` lists the inherited capabilities whose status the child
has never set for itself, such as `recipes/scale-a-recipe` and
`recipes/share-a-recipe`. It exits 1 whenever it reports anything.
`recipes/add-a-recipe` is not listed: its override set a status.

```sh
cd examples/simple-inheritance/recipes-mobile
tcw capabilities drift
```

### 22. A stage turned off

`recipes-mobile/.tcw/tcw-config.yaml` sets `work.stages.qa.enabled: false`.
Its completed item, "Save recipes for offline use", went from `review`
straight to `completed`, with only a review verdict and no `qa/` folder.
`recipes`, whose `qa` stage is on, has a completed item, "Print a recipe",
with both verdicts.

```sh
cd examples/simple-inheritance/recipes-mobile
tcw work lifecycle
tcw work show 2026-12-10-save-recipes-for-offline-use
```
