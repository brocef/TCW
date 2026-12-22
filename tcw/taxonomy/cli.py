"""`tcw taxonomy` — the nouns.

stdout carries each command's product and nothing else (TCW-73 Design 1):
`add` prints the new entry's full identifier, `list` and `search` one full
identifier per line (`<project>.taxonomy/<slug>`, TCW-110 Design 4), `show`
the record, `path` the store folder; `rm` prints nothing. Every file a write
changed is named on stderr, and so is each warning about the project's view
(TCW-112 Design 3.2). A failure is raised for the top-level handler to print
and turn into its exit code.
"""

import argparse

from tcw import exit as codes
from tcw.cli_help import command, group
from tcw.errors import BackendError, InheritedUnavailable, UsageError
from tcw.labels import parse_changes, parse_filter
from tcw.locate import find_tree_writable
from tcw.output import changed, own_only, print_json, say
from tcw.scope import scope_options
from tcw.tree_scope import (LEFT_OUT, active_store, covered_for, missing_key, name_line,
                            print_rows, refuse_local, scope_keys, show_lines, show_row,
                            term_detail, warn_incomplete)
from tcw.limit import limit_option
from tcw.stdin import read_piped_stdin
from tcw.store.base import NotASlug
from tcw.store.fs import FsTaxonomyStore, find_component_project, no_store_here

NAME = "taxonomy"


def _missing() -> BackendError:
    return no_store_here(NAME)


def _store() -> FsTaxonomyStore:
    project = find_component_project(NAME)
    if project is None:
        raise _missing()
    return FsTaxonomyStore.open(project)


def _covered(args: argparse.Namespace):
    return covered_for(args, NAME, _missing)


def _list(args: argparse.Namespace) -> int:
    refuse_local(args)
    # Parsed before any store is read, so a malformed filter is a usage
    # error alone (TCW-179 spec D6.7).
    labels = parse_filter(args.label or [])
    return print_rows(_covered(args), NAME, args.json, limit=args.limit, labels=labels)


def _search(args: argparse.Namespace) -> int:
    labels = parse_filter(args.label or [])
    return print_rows(_covered(args), NAME, args.json, limit=args.limit,
                      query=args.query, labels=labels)


def _show(args: argparse.Namespace) -> int:
    covered = _covered(args)
    st = active_store(covered, NAME)
    row = show_row(covered, NAME, args.path, say=say)
    term = row.obj
    covered.warn(LEFT_OUT[NAME][1], say)
    if term.partial and st.view_error is not None:
        own_only(st.view_error, term.owner)
    warn_incomplete(term, say)
    detail = term_detail(term)
    if args.json:
        projects = covered.projects_json()
        print_json(None, {"term": {**detail, **missing_key(term), **scope_keys(row)},
                          **({} if projects is None else {"projects": projects})})
        return codes.OK
    overridden, _ = show_lines(covered, row)
    lines = [f"full-id: {term.full_id}", f"owner: {term.owner}",
             *([f"parent: {term.parent}"] if term.parent is not None else []),
             *([f"overrides: {term.overrides}"] if term.overrides is not None else []),
             *overridden,
             *(["partial: inherited content could not be read"] if term.partial else []),
             name_line(term), f"kind: {term.kind}"]
    if term.labels:
        lines += ["labels:", *(f"  {k}: {v}" for k, v in term.labels.items())]
    if row.labels_by_project:
        # Each project's labels on its own line (TCW-179 spec D5.3).
        lines += ["labels by project:", *(
            f"  {e['project']}: "
            + (", ".join(f"{k}: {v}" for k, v in e["labels"].items()) or "(none)")
            for e in row.labels_by_project)]
    for key in ("vocabulary", "relatesTo", "attachments"):
        if detail[key]:
            lines.append(f"{key}: {', '.join(detail[key])}")
    body = term.description.strip()
    if body:
        lines += ["", "description:",
                  *(f"  {line}" if line else "" for line in body.splitlines())]
    print("\n".join(lines))
    return codes.OK


def _path(args: argparse.Namespace) -> int:
    print(_store().root)
    return codes.OK


def _add(args: argparse.Namespace) -> int:
    if args.flat and not args.parent:
        raise UsageError("--flat keeps a child's folder out of its parent's; "
                         "give the parent with --parent")
    labels = parse_changes(args.label or [], allow_clear=False)
    st = _store()
    try:
        term = st.add(args.name, slug=args.slug, parent=args.parent,
                      description=read_piped_stdin(), kind=args.kind,
                      vocabulary=args.vocab, flat=args.flat, report=say,
                      labels=labels or None)
    except NotASlug as error:
        raise UsageError(f"--slug {error}") from None
    changed(st.changed)
    if term.overrides is not None:
        # At a path the project inherits, the new term is an override
        # holding only what differs (TCW-112 Design 4.1).
        say(f"{term.full_id} overrides {term.overrides}")
    print(term.full_id)
    return codes.OK


def _set(args: argparse.Namespace) -> int:
    """Change a term's labels (TCW-179 spec D4.2) and its parent (TCW-121):
    the project's own declaration at the path, written as an override when
    the term is inherited; prints nothing."""
    if not args.label and args.parent is None:
        raise UsageError("give --parent, or at least one --label K=V, or K= to clear K")
    changes = parse_changes(args.label, allow_clear=True) if args.label else {}
    st = _store()
    target, wrote = st.set_labels(args.path, changes, parent=args.parent)
    changed(st.changed)
    if not wrote:
        say(f"{target}: {'no label' if args.parent is None else 'nothing'} changed")
    if args.parent is not None:
        try:
            term = st.get_local(target.id_path)
        except InheritedUnavailable:        # the write is done, and stands
            term = st.declaration(target.id_path)
        # As `capabilities set` warns: not for an override, whose folder is
        # where the inherited term's path puts it.
        if term is not None and term.overrides is None \
                and (warning := st.folder_disagreement(term)):
            say(f"warning: {warning}")
    return codes.OK


def _rm(args: argparse.Namespace) -> int:
    st = _store()
    target = find_tree_writable(st, args.path, removing=True)
    try:
        st.remove(target)
    finally:
        # A removal that stops partway has still deleted files; name them.
        changed(st.changed)
    try:
        now = st.get_view(target.id_path)
    except (InheritedUnavailable, BackendError):
        now = None
    if now is not None:
        # The removed term was an override (TCW-112 Design 4.4).
        say(f"{target.id_path} now shows {now.full_id}")
    return codes.OK


def _label_filter(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--label", action="append", metavar="K=V",
                        help="keep only entries labelled K=V; also K!=V, or K for "
                             "any value; the same key twice matches either value, "
                             "different keys must all match")


def add_subparser(sub: argparse._SubParsersAction) -> None:
    p = group(sub, NAME, help="vocabulary and feature entries")
    g = p.add_subparsers(dest="cmd", required=True)

    pl = command(g, "list", help="every entry's full identifier",
                 prints="one full identifier per line, or --json", writes="nothing",
                 examples=["taxonomy list", "taxonomy list --scope up --json",
                           "taxonomy list --scope down"])
    pl.add_argument("--local", action="store_true", help=argparse.SUPPRESS)
    scope_options(pl)
    _label_filter(pl)
    limit_option(pl)
    pl.add_argument("--json", action="store_true",
                    help='print {"schema": 2, "terms": [...]}, and "projects" when the '
                         'scope is not own')
    pl.set_defaults(stores_written=(), func=_list)

    pa = command(g, "add", help="create a vocabulary term or feature; the "
                                "description is read from stdin",
                 prints="the new entry's full identifier",
                 writes="the entry's files, each named on stderr",
                 examples=["taxonomy add Invoice", "taxonomy add Refund --parent invoice",
                           "taxonomy add Refund --parent invoice --flat",
                           "taxonomy add 'Pay an invoice' --kind feature --vocab invoice"])
    pa.add_argument("name", help="display name of the entry (source of the default slug)")
    pa.add_argument("--slug", help="leaf slug (default: the name, slugified)")
    pa.add_argument("--parent", help="the term this one belongs under: its full "
                                     "identifier or its path here; the folder is made "
                                     "inside it when it is this project's own")
    pa.add_argument("--flat", action="store_true",
                    help="with --parent: make the folder at the top of the taxonomy "
                         "folder, not inside the parent's; the parent is recorded "
                         "all the same")
    pa.add_argument("--kind", choices=("vocabulary", "feature"),
                    help="taxonomy object kind (default: vocabulary, or for an entry "
                         "at a path this project inherits, the inherited entry's)")
    pa.add_argument("--vocab", action="append", metavar="REF",
                    help="vocabulary ref a feature involves; repeat for more")
    pa.add_argument("--label", action="append", metavar="K=V",
                    help="a label to write on the entry; repeat for more")
    pa.set_defaults(stores_written=("taxonomy",), func=_add)

    pset = command(g, "set", help="change an entry's labels or parent; at an inherited "
                                  "entry, writes this project's override",
                   prints="nothing",
                   writes="the entry's state file (its description.md under record-layout: front-matter), named on stderr",
                   examples=["taxonomy set invoice --label audience=public",
                             "taxonomy set invoice --label tier=",
                             "taxonomy set refund --parent invoice"])
    pset.add_argument("path", help="the entry: its full identifier or its path here")
    pset.add_argument("--label", action="append", metavar="K=V",
                      help="set K to V, or with K= clear K; repeat for more")
    pset.add_argument("--parent", help="the term this one belongs under; its full "
                                       "identifier or its path here; an empty value "
                                       "clears it")
    pset.set_defaults(stores_written=("taxonomy",), func=_set)

    ps = command(g, "show", help="read an entry", prints="the record, or --json",
                 writes="nothing", examples=["taxonomy show invoice",
                                             "taxonomy show shared.taxonomy/invoice --json",
                                             "taxonomy show invoice --scope up"])
    ps.add_argument("path",
                    help="the entry: its full identifier (<project>.taxonomy/<path>), "
                         "or its path in this project, e.g. event/log-batch")
    scope_options(ps)
    ps.add_argument("--json", action="store_true",
                    help='print {"schema": 2, "term": {...}}, and "projects" when the '
                         'scope is not own')
    ps.set_defaults(stores_written=(), func=_show)

    command(g, "path", help="print the taxonomy store folder", prints="the folder",
            writes="nothing", examples=["taxonomy path"]).set_defaults(stores_written=(), func=_path)

    pr = command(g, "rm", help="remove a local entry, an override included",
                 prints="nothing",
                 writes="removes the entry's files, each named on stderr",
                 examples=["taxonomy rm invoice/refund"])
    pr.add_argument("path", help="the local entry to remove: its full identifier "
                                 "or its path")
    pr.set_defaults(stores_written=("taxonomy",), func=_rm)

    from tcw.move import add_tree_commands
    add_tree_commands(g, command, "taxonomy", "term", "taxonomy rename invoice bill",
                      "taxonomy move invoice/refund --top")

    pse = command(g, "search", help="entries whose name or description holds the text",
                  prints="one full identifier per line, or --json", writes="nothing",
                  examples=["taxonomy search refund", "taxonomy search refund --json",
                            "taxonomy search refund --scope down"])
    pse.add_argument("query", help="text matched case-insensitively in names + descriptions")
    scope_options(pse)
    _label_filter(pse)
    limit_option(pse)
    pse.add_argument("--json", action="store_true",
                     help='print {"schema": 2, "terms": [...]}, and "projects" when the '
                          'scope is not own')
    pse.set_defaults(stores_written=(), func=_search)

    from tcw.axis_procedures import add_procedure_command
    add_procedure_command(g, "taxonomy")
