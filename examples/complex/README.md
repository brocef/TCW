# The `complex` example: a family of five projects

This setup is five TCW projects for one made-up online shop, laid out the way
a monorepo might hold them. `company` holds what the whole company shares.
`payments` is a library that takes card payments, kept apart under
`libraries/`. `shop` is the online shop, built on both. `shop-web` and
`shop-mobile` are its web pages and its phone app.

```
examples/complex/
├── company/                 project `company`: the top of the family
├── libraries/
│   └── payments/            project `payments`: a library others read
│       └── .tcw/tcw-manifest.yaml    places `company`
├── shop/                    project `shop`: parents `company` and `payments`
│   └── .tcw/tcw-manifest.yaml        places `payments`
├── shop-web/                project `shop-web`: child of `shop`
└── shop-mobile/             project `shop-mobile`: child of `shop`
```

The links between them:

- `company` has no parents. It holds the taxonomy terms `customer` and
  `order`, the capabilities `accounts/sign-in` and `checkout/pay`, and the
  tags `bug`, `feature` and `security`.
- `payments` takes only `company`'s taxonomy (`inherit: [taxonomy]`). It
  has its own `checkout/pay` ("Pay by card") and `payments/refund`, and one
  work item, "Support card refunds", at `implement`.
- `shop` lists `company`, then `payments`, as parents, and `shop-web` and
  `shop-mobile` as children. It has one work item, "Launch the new
  storefront", at `plan`.
- `shop-web` takes `shop`'s taxonomy and capabilities but not its
  configuration, and keeps its records in the `front-matter` layout.
- `shop-mobile` takes everything from `shop`.

## Before you run anything

**Run every command inside one of the five project folders**:
`examples/complex/company`, `examples/complex/libraries/payments`,
`examples/complex/shop`, `examples/complex/shop-web` or
`examples/complex/shop-mobile`. The folders above them, `examples/complex/`,
`examples/complex/libraries/` and `examples/`, are not TCW projects, so a
`tcw` command run there would find the TCW repository's own project instead.
Every command block below starts with the `cd` it needs, written from the
root of the TCW repository.

**Commands that write change the checked-in files.** Reading commands
(`list`, `show`, `info`, `validate` and the like) change nothing. Commands
that write (`add`, `set`, `rm`, `advance` and the like) change files in the
example. To try them, copy the whole `complex` folder somewhere else first,
keeping the five projects where they are inside it, and run them in the
copy; or afterwards put the example back with `git checkout -- examples/` and
remove any new files that `git status` lists.

To browse a project in a web page instead, `tcw serve` run in its folder
opens TCW's local web app.

**Only tags pass down a parent link.** Of the configuration, only
`work.tags` and `work.jira` are inherited. Stages, hooks, procedures and
documentation entries are each project's own.

**`show` of a record the project does not own needs `--scope up`.** For
example, `checkout/pay` in `shop-web` belongs to `shop`, so in `shop-web`
`tcw capabilities show checkout/pay` refuses and says to add `--scope up`.

## What it shows

The numbers are the rows of the feature list in the TCW-191 spec.

### 23. Three levels, and the load order

`company` is a parent of `shop`, which is a parent of `shop-web`.
`shop-web/.tcw/tcw-config.yaml` names only `shop`; the levels above come
with it. `project info` lists the **load order**, the order TCW reads the
family in, farthest first: `company, payments, shop, shop-web`.

```sh
cd examples/complex/shop-web
tcw project info
```

### 24. Two parents with an object at the same path

`company` and `payments` both have a capability at `checkout/pay`, and
neither inherits it from the other (`payments` takes only `company`'s
taxonomy). A project that lists both as parents has two candidates for
that path. TCW uses the one from the parent that comes later in the load
order, `payments`, and `tcw validate` warns, because that may not be what
the project wants. The warning names both parents and the path, says
which one `shop` uses, and gives the remedy: give `shop` a complete object
of its own at `checkout/pay`, with a name, a `Status` and a description.

`shop` has made that choice: `shop/docs/capabilities/checkout/pay/` holds
a complete object of its own, "Pay at checkout", with a name, a `Status`
and a description. So `tcw validate` is clean in `shop` and in both its
children. `tcw capabilities add` is refused at an inherited path, so the
record was made with `tcw capabilities set checkout/pay --status
Supported`, and its name and `description.md` were written by hand.

```sh
cd examples/complex/shop
tcw validate
tcw capabilities show checkout/pay
```

To see the warning, remove `shop/docs/capabilities/checkout/` in a copy and
run `tcw validate` again; `tcw capabilities show checkout/pay --scope up`
then shows "Pay by card", from `payments`.

### 25. A manifest that places a project the search cannot find

TCW finds a parent by looking in the folders next to the project and in
each folder above it. `payments` is inside `libraries/`, so from `shop`
that search does not reach it. `shop/.tcw/tcw-manifest.yaml`, committed
with the project, places it:

<!-- prettier-ignore -->
```yaml
projects:
  payments: ../libraries/payments
```

The same holds the other way round: from inside `libraries/`, the search
does not reach `company`, so `libraries/payments/.tcw/tcw-manifest.yaml`
places it at `../../company`.

```sh
cd examples/complex/shop
tcw project info --json
tcw validate
```

Without the manifest, `tcw validate` in `shop` reports `payments` as
unresolved.

### 26. Placing a moved project with `TCW_PROJECT_<ID>`

A variable named `TCW_PROJECT_` and a project's ID in capitals places that
project on this machine, before any manifest is read. If `payments` were
moved out of this folder, `TCW_PROJECT_PAYMENTS` would tell `shop` where it
went. `payments`' own manifest would then place `company` relative to the
old folder, which TCW refuses, so `TCW_PROJECT_COMPANY` is needed as well.
Here the manifest already places `payments`, so the command below prints
the same as plain `tcw project info`; it shows how the variable is written.
To see it matter, move `libraries/payments` elsewhere in a copy, delete
`shop/.tcw/tcw-manifest.yaml`, and set `TCW_PROJECT_PAYMENTS` to the
folder it moved to and `TCW_PROJECT_COMPANY` to `company`'s folder.

```sh
cd examples/complex/shop
TCW_PROJECT_PAYMENTS=../libraries/payments tcw project info
```

### 27. Choosing what each parent link passes

`shop-web` names its parent as `{id: shop, inherit: [taxonomy,
capabilities]}`, leaving out `config`. Its `work.tags` list starts with
`- inherit: true`, which asks for the parents' tags, but the link passes
none, so `shop-web` has only its own tag, `web`. Its taxonomy and
capabilities still come from `shop` and the projects above it.

```sh
cd examples/complex/shop-web
tcw work tags list
tcw capabilities list --scope up
tcw taxonomy list --scope up
```

`shop-mobile` names `shop` with no `inherit:`, which means everything, so
its tags are `company`'s and `shop`'s with its own `mobile` added.

```sh
cd examples/complex/shop-mobile
tcw work tags list
```

### 28. Children, and `--scope down`

`shop/.tcw/tcw-config.yaml` lists `shop-web` and `shop-mobile` under
`children:`, so commands run in `shop` can reach them with `--scope down`.
A listed child must name its parent back: if `shop-mobile` dropped `shop`
from its `parents:`, `tcw validate` in `shop` would report an error.

```sh
cd examples/complex/shop
tcw capabilities list --scope down
```

### 29. Work items that refer to another project's items

`shop-mobile`'s item "Add Apple and Google Pay" is blocked by `payments`'
item "Support card refunds", named by its full identifier. `shop-web`'s
item "Build the product page" is a child of `shop`'s item "Launch the new
storefront". A child item in another project cannot be nested in its
parent's folder, so it sits at the top of `shop-web/docs/work/` and records
its parent in `tcw-work-item.yaml`.

```sh
cd examples/complex/shop-mobile
tcw work show 2026-12-10-add-apple-and-google-pay
```

```sh
cd examples/complex/shop-web
tcw work show 2026-12-10-build-the-product-page
```

### 30. Fields kept as front matter

`shop-web/.tcw/tcw-config.yaml` sets `record-layout: front-matter`, so each
capability's fields are at the top of its `description.md`, between two
`---` lines, with no `tcw-capability.yaml` beside it. Open
`shop-web/docs/capabilities/accounts/sign-in/description.md`, an override
of `company`'s `accounts/sign-in` that sets `Priority: P0`, and
`shop-web/docs/capabilities/web/browse/description.md`, a complete record.
The layout was set with `tcw project convert-records --to front-matter`,
which also sets the project's `tcw-version` to one that reads that layout
(4.3.0 or later).

```sh
cd examples/complex/shop-web
tcw capabilities show accounts/sign-in
```

### 31. Changing another project's record is refused

`checkout/pay` in `shop-web` is `shop`'s record. Removing it from
`shop-web` is refused (exit 3), and the message says to run the command in
`shop`: a project changes only its own records.

```sh
cd examples/complex/shop-web
tcw capabilities rm checkout/pay
```

### 32. Looking at the family from `shop`

`project list` names every project connected to `shop`: its parents, the
library, and its children. `project info` gives its parents, children and
load order. `project config --origin` shows its configuration with where
each value came from: the tags `bug`, `feature` and `security` are marked
as coming from `company`, and `storefront` from `shop` itself.

```sh
cd examples/complex/shop
tcw project list
tcw project info
tcw project config --origin
```
