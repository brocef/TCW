"""Change one key of a project's `tcw-config.yaml` without rewriting the file.

**Filesystem-adapter detail, not part of the storage-neutral model.** "Set a key
in the project's configuration" is an operation any store could offer; keeping a
text file's comments and layout while doing it means something only for a text
file. So this module is private to `fs.py`, and knows nothing about stores.

It used to be `yaml.safe_dump` of the whole mapping, which kept keys and values
but deleted every comment, reflowed long strings and re-indented the file — the
one TCW file people annotate by hand. Now the change is spliced into the
original text at the positions PyYAML reports for each YAML node (`yaml.compose`),
and nothing else in the file is touched.

**Every edit is verified before it is returned, and refused rather than
rewritten.** The new text must parse to exactly the intended mapping *and* differ
from the original only inside the stretches the edit declared, with no anchor
and no comment it was not entitled to remove inside them. Meaning alone is not
enough: a lost comment, or a change at an anchor that other keys alias, can both
leave the parsed mapping looking right. A file that cannot be edited this way
gets `ConfigEditRefused`, telling the user what to change by hand. Only a
missing or empty file is written whole, because it has nothing to lose.

Position quirks this relies on, each measured against PyYAML rather than read
from its documentation, and each pinned by a test in `tests/test_config_edit.py`:

- A block collection's end mark lies at the start of the *next* token, after any
  comment lines that follow it, so the end of an entry is taken from its last
  scalar, never from the collection.
- A null written as nothing (`taxonomy:` or `extends: # note`) is a zero-width
  YAML node right after the colon.
- A block scalar's end mark is the start of the following line.
- An alias YAML node *is* the anchored YAML node, so its marks point at the anchor.
"""

from __future__ import annotations

import copy
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from tcw.project_files import VERSION_KEY, version_line
from tcw.store.yaml_source import load as _load_named_yaml, safe_load
from tcw.output import path_text


class ConfigEditRefused(ValueError):
    """The file cannot be changed without rewriting it; the message says what
    to change by hand. A `ValueError`, so every command already prints it as a
    one-line `tcw <cmd>: …` error."""


#: Stands for a list's leading `inherit: true` entry among its plain values
#: (TCW-109 Design 6.2): a string no YAML scalar can be.
INHERIT = "\x00inherit"


@dataclass(frozen=True)
class SetList:
    """Set `<section>.<key>` to the list of `values`; with `inherit`, after
    one leading `inherit: true` entry."""
    section: str
    key: str
    values: tuple[str, ...]
    inherit: bool = False

    @property
    def entries(self) -> tuple[str, ...]:
        return (INHERIT, *self.values) if self.inherit else tuple(self.values)


@dataclass(frozen=True)
class SetScalar:
    section: str
    key: str
    value: str


@dataclass(frozen=True)
class Remove:
    """Remove `<section>.<key>`, and the section too when nothing is left in it."""
    section: str
    key: str


@dataclass(frozen=True)
class SetId:
    value: str


@dataclass(frozen=True)
class RenameKey:
    """Rename the key at `path` to `new`, keeping its value and its place
    (TCW-116 Design 2.8). `path` runs from the top of the file: a string
    for a mapping key, a number for a list entry. A key an alias reaches
    from two paths is the same key, renamed once."""
    path: tuple[str | int, ...]
    new: str


@dataclass(frozen=True)
class RemoveTop:
    """Remove the top-level `key` and the whole block under it, and with
    `comments` the comment lines that `block_comments` counts to it: those
    directly above the key, and the indented ones after the last entry. The
    comments on the removed lines go with them; `edit_text` lists them in its
    `dropped` argument, for the caller to report, less those that a `SetTop`
    of the same call writes again."""
    key: str
    comments: bool = False


@dataclass(frozen=True)
class SetTop:
    """Set the top-level `key` to `value`, which may be a list or mapping of
    any depth. A new key goes after the top-level key `after` when the file
    has it, else at the end of the file. `lead` holds the comment lines to
    write above the key, and `above`, for a list, those to write above each
    item."""
    key: str
    value: object
    after: str | None = None
    lead: tuple[str, ...] = ()
    above: tuple[tuple[str, ...], ...] = ()


Edit = SetList | SetScalar | Remove | SetId | RenameKey | RemoveTop | SetTop


@dataclass(frozen=True)
class BlockComments:
    """The comments of a top-level block of groups of entries, such as a 3.x
    `projects:`. `lead`: the comment lines directly above the block's key and
    not indented deeper, none when it is the file's first key, since they may
    be about the file. `entries`: by group and key, the comments of each
    entry, in the order written: those on its lines, those above it, and
    those after it that are indented deeper, or that end its group at its
    own depth."""
    lead: tuple[str, ...] = ()
    entries: dict[tuple[str, str], tuple[str, ...]] = field(default_factory=dict)


@dataclass(frozen=True)
class _Replacement:
    """Replace `original[start:end]` with `text`; `start == end` inserts."""
    start: int
    end: int
    text: str


class _Refuse(Exception):
    """Internal: why an edit cannot be made. Turned into `ConfigEditRefused`
    with the instruction for the edit that raised it."""


def read_text(path: Path) -> str | None:
    """The file's text exactly as stored — no line-ending translation, which
    `Path.read_text` would do — or None when it does not exist."""
    if not path.exists():
        return None
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def _walk(data, path):
    """The value at `path` in parsed data, or None when it is not there."""
    for part in path:
        if isinstance(part, int):
            if not isinstance(data, list) or not -len(data) <= part < len(data):
                return None
            data = data[part]
        else:
            if not isinstance(data, dict) or part not in data:
                return None
            data = data[part]
    return data


def _renamed(mapping, edit: RenameKey) -> None:
    """Rename in place, so that every alias of the mapping sees it."""
    parent = _walk(mapping, edit.path[:-1])
    old = edit.path[-1]
    if not isinstance(parent, dict) or old not in parent or edit.new in parent:
        return
    items = [(edit.new if k == old else k, v) for k, v in parent.items()]
    parent.clear()
    for key, value in items:
        parent[key] = value


def intended(mapping: dict, edits: list[Edit]) -> dict:
    """`mapping` with `edits` applied — what the file must parse to afterwards."""
    out = copy.deepcopy(mapping) if any(isinstance(e, RenameKey) for e in edits) \
        else dict(mapping)
    for edit in edits:
        if isinstance(edit, SetId):
            out["id"] = edit.value
            continue
        if isinstance(edit, RenameKey):
            _renamed(out, edit)
            continue
        if isinstance(edit, RemoveTop):
            out.pop(edit.key, None)
            continue
        if isinstance(edit, SetTop):
            out[edit.key] = copy.deepcopy(edit.value)
            continue
        section = out.get(edit.section)
        section = dict(section) if isinstance(section, dict) else {}
        if isinstance(edit, Remove):
            section.pop(edit.key, None)
            if section:
                out[edit.section] = section
            else:
                out.pop(edit.section, None)
            continue
        section[edit.key] = (([{"inherit": True}] if edit.inherit else [])
                             + list(edit.values) if isinstance(edit, SetList)
                             else edit.value)
        out[edit.section] = section
    return out


def _dotted(path) -> str:
    return "".join(f"[{p}]" if isinstance(p, int) else (f".{p}" if i else str(p))
                   for i, p in enumerate(path))


def edit_text(path: Path, text: str | None, edits: list[Edit], *,
              versioned: bool = False, dropped: list[str] | None = None) -> str | None:
    """The new file text, or None when the edits change nothing.

    `path` only names the file in a refusal. `text` is what `read_text` returned.
    With `versioned`, a file without a top-level `tcw-version` gets
    `version_line()` as its first line (TCW-116 Design 2.8). The comments a
    `RemoveTop` takes with its block are appended to `dropped`.
    """
    if text is None or not text.lstrip("\ufeff").strip():
        target = intended({}, edits)
        if not target:
            return version_line() if versioned else None
        # A file TCW creates records the version that wrote it, first
        # (TCW-106 Design 3.1).
        return version_line() + yaml.safe_dump(target, sort_keys=False,
                                               allow_unicode=True)
    mapping = _load(text, path)
    if not isinstance(mapping, dict):
        mapping = {}
    for edit in edits:
        if isinstance(edit, RenameKey):
            parent = _walk(mapping, edit.path[:-1])
            has_old = isinstance(parent, dict) and edit.path[-1] in parent
            has_new = isinstance(parent, dict) and edit.new in parent
            if has_old == has_new:
                why = (f"both `{_dotted(edit.path)}` and `{edit.new}` are written"
                       if has_old else f"`{_dotted(edit.path)}` is not written in the file")
                raise ConfigEditRefused(f"{path_text(path)}: cannot rename {_dotted(edit.path)} "
                                        f"({why}); {_instruction(edit, None, mapping)}")
    target = intended(mapping, edits)
    version = None
    if versioned and VERSION_KEY not in mapping:
        version = version_line()
        target = {**safe_load(version), **target}
    if target == mapping:
        return None
    doc = _Document(text)
    replacements: list[_Replacement] = []
    written: list[Edit] = []
    allowed: set[int] = set()
    if version is not None:
        replacements.append(_Replacement(doc.bom, doc.bom, version.replace("\n", doc.nl)))
    root = doc.root
    if root is not None and doc.is_null(root) and root.start_mark.index != root.end_mark.index:
        # A document that is only `~` or `null`: that token goes, the keys follow.
        replacements.append(_Replacement(root.start_mark.index, root.end_mark.index, ""))
    for edit in edits:
        if intended(mapping, [edit]) == mapping:
            continue                       # this one changes nothing
        try:
            made, ok = doc.plan(edit, mapping)
        except _Refuse as why:
            raise ConfigEditRefused(_message(path, edit, doc, mapping, str(why))) from None
        replacements += [r for r in made if r not in replacements]   # an alias's twin
        written += [edit]
        allowed |= ok
    replacements.sort(key=lambda r: (r.start, r.end))
    for before, after in zip(replacements, replacements[1:]):
        if after.start < before.end:
            raise ConfigEditRefused(_message(path, edits[0], doc, mapping,
                                             "two changes overlap"))
    new = _assemble(text, replacements)
    _verify(path, text, new, replacements, allowed, target,
            instruction="; and ".join(_instruction(e, doc, mapping) for e in edits)
            or "edit it by hand",
            headline="cannot " + (", ".join(_what(e, mapping) for e in edits)
                                  or "add tcw-version"))
    if dropped is not None:
        again = Counter(c for e in written if isinstance(e, SetTop)
                        for lines in (e.lead, *e.above) for c in lines)
        for comment in (doc.comment_at(c) for r in replacements
                        for c in doc.comments_in(r.start, r.end) if c in allowed):
            if again[comment]:
                again[comment] -= 1
            else:
                dropped += [comment]
    return new


def block_comments(text: str | None, key: str) -> BlockComments:
    """The comments of the top-level block `key` in `text`."""
    if text is None:
        return BlockComments()
    doc = _Document(text)
    try:
        pairs = doc.pairs()
    except _Refuse:
        return BlockComments()
    found = doc.find(pairs, key)
    if found is None:
        return BlockComments()
    k, v = found
    lead = () if pairs[0][0] is k else tuple(
        doc.comment_at(c) for c in doc.lead_comments(k))
    entries: dict[tuple[str, str], tuple[str, ...]] = {}
    groups = doc.block_pairs(k, v)
    ends = [doc.line_start(group.start_mark.index) for group, _ in groups[1:]]
    for (group, held), group_end in zip(groups, [*ends, doc.block_tail(k, v)]):
        at = doc.next_line(group.start_mark.index)
        before = None
        for entry, value in doc.block_pairs(group, held):
            start = max(at, doc.line_start(entry.start_mark.index))
            end = doc.next_line(max(doc.end_of(value), entry.end_mark.index) - 1)
            for c in doc.comments_in(at, end):
                owner = before if before is not None and c < start and \
                    doc.column(c) > doc.column(before.start_mark.index) else entry
                key_of = (group.value, owner.value)
                entries[key_of] = (*entries.get(key_of, ()), doc.comment_at(c))
            at, before = max(at, end), entry
        for c in doc.comments_in(at, group_end):
            if before is not None and doc.column(c) >= doc.column(before.start_mark.index):
                key_of = (group.value, before.value)
                entries[key_of] = (*entries.get(key_of, ()), doc.comment_at(c))
    return BlockComments(lead, entries)


# ── reading ─────────────────────────────────────────────────────────────────

def _load(text: str, path: Path | str = "the edited text"):
    from tcw.store.fs import _UniqueKeyLoader    # fs.py imports this module
    return _load_named_yaml(text, path, _UniqueKeyLoader)


def _assemble(text: str, replacements: list[_Replacement]) -> str:
    out, cursor = [], 0
    for r in replacements:
        out += [text[cursor:r.start], r.text]
        cursor = r.end
    return "".join(out) + text[cursor:]


class _Document:
    """The original text, its composed tree, and the position arithmetic."""

    def __init__(self, text: str):
        self.text = text
        self.root = yaml.compose(text)
        first_break = text.find("\n")
        self.nl = "\r\n" if first_break > 0 and text[first_break - 1] == "\r" else "\n"
        self.bom = 1 if text.startswith("\ufeff") else 0
        self.appended = False
        tokens = list(yaml.scan(text))
        self.anchors = [t.start_mark.index for t in tokens
                        if isinstance(t, yaml.AnchorToken)]
        self.anchor_names = {t.start_mark.index: t.value for t in tokens
                             if isinstance(t, yaml.AnchorToken)}
        self.aliases = [(t.start_mark.index, t.value) for t in tokens
                        if isinstance(t, yaml.AliasToken)]
        scalars = [(t.start_mark.index, t.end_mark.index) for t in tokens
                   if isinstance(t, yaml.ScalarToken)]
        marks = [m.start() for m in re.finditer("#", text)
                 if (m.start() == self.bom or text[m.start() - 1] in " \t\r\n")
                 and not any(s <= m.start() < e for s, e in scalars)]
        # A comment runs to the end of its line, with any `#` in it.
        self.comments = [c for before, c in zip([None, *marks], marks)
                         if before is None or "\n" in text[before:c]]

    # -- lines --

    def line_start(self, i: int) -> int:
        return max(self.text.rfind("\n", 0, i) + 1, self.bom)

    def line_end(self, i: int) -> int:
        """Where the line holding position `i` ends, before its line break."""
        j = self.text.find("\n", i)
        if j == -1:
            return len(self.text)
        return j - 1 if j > 0 and self.text[j - 1] == "\r" else j

    def next_line(self, i: int) -> int:
        """The start of the line after the one holding `i` (or the end of text)."""
        j = self.text.find("\n", i)
        return len(self.text) if j == -1 else j + 1

    def column(self, i: int) -> int:
        return i - self.line_start(i)

    def comment_at(self, c: int) -> str:
        return self.text[c:self.line_end(c)].rstrip()

    def lead_comments(self, k) -> list[int]:
        """The comment lines directly above key `k`'s line, in order."""
        found: list[int] = []
        start = self.line_start(k.start_mark.index)
        while start > self.bom:
            above = self.line_start(start - 1)
            at = self.comment_line(above, start)
            if at is None or self.column(at) > self.column(k.start_mark.index):
                break
            found.insert(0, at)
            start = above
        return found

    def comment_line(self, start: int, end: int) -> int | None:
        """Where the comment starts that is all the line `start` to `end` holds."""
        line = self.text[start:end]
        at = start + len(line) - len(line.lstrip())
        return at if at < end and at in self.comments else None

    def block_tail(self, k, v) -> int:
        """The end of `k`'s block with the comment lines after its last line
        that are indented deeper than `k`, and empty lines before those."""
        end = at = self.block_span(k, v)[1]
        while at < len(self.text):
            after = self.next_line(at)
            if self.text[at:after].strip():
                comment = self.comment_line(at, after)
                if comment is None or self.column(comment) <= self.column(k.start_mark.index):
                    break
                end = after
            at = after
        return end

    def block_pairs(self, k, v) -> list:
        """The pairs of `k`'s value `v` when it is a mapping written there,
        with scalar keys; else none."""
        if not isinstance(v, yaml.MappingNode) or self.is_alias(k, v):
            return []
        return [(a, b) for a, b in v.value if isinstance(a, yaml.ScalarNode)]

    def comments_in(self, start: int, end: int) -> list[int]:
        return [c for c in self.comments if start <= c < end]

    def end_of(self, node, seen=None) -> int:
        """The position just after the last character that belongs to `node`.

        Not `node.end_mark` for a block collection, which runs past the comment
        lines that follow it. The maximum over the whole subtree, so an alias
        inside it (whose marks point back at its anchor) cannot pull it short.
        """
        seen = seen if seen is not None else set()
        if id(node) in seen:
            return 0
        seen.add(id(node))
        if isinstance(node, yaml.ScalarNode) or node.flow_style:
            return node.end_mark.index
        children = (node.value if isinstance(node, yaml.SequenceNode)
                    else [n for pair in node.value for n in pair])
        return max([node.start_mark.index] + [self.end_of(c, seen) for c in children])

    def document_end(self) -> tuple[int, str]:
        """Where to append, and the line break to put in front of the new lines.

        Before a closing `...`, which may itself be followed by blank or comment
        lines. The line break is owed once: a second append to the same place
        follows the first one's own final break.
        """
        lines = self.text.splitlines(keepends=True)
        at = len(self.text)
        for line in reversed(lines):
            at -= len(line)
            if line.strip() == "...":
                return at, ""
            if line.strip() and not line.lstrip().startswith("#"):
                break
        if self.text.endswith("\n") or self.appended:
            return len(self.text), ""
        self.appended = True
        return len(self.text), self.nl

    # -- finding --

    def pairs(self):
        if self.root is None or self.is_null(self.root):     # `---`, `~`: no keys
            return []
        if not isinstance(self.root, yaml.MappingNode) or self.root.flow_style:
            raise _Refuse("the file is not a block mapping")
        return self.root.value

    @staticmethod
    def find(pairs, name):
        for k, v in pairs:
            if isinstance(k, yaml.ScalarNode) and k.value == name:
                return k, v
        return None

    def unit(self, section_pair=None) -> int:
        """Spaces per indentation level: the section's own, then the file's."""
        candidates = [section_pair] if section_pair else []
        candidates += list(self.pairs())
        for pair in candidates:
            if pair is None:
                continue
            k, v = pair
            if isinstance(v, yaml.MappingNode) and not v.flow_style and v.value:
                gap = self.column(v.value[0][0].start_mark.index) - self.column(k.start_mark.index)
                if gap > 0:
                    return gap
        return 2

    # -- rendering --

    @staticmethod
    def scalar(value: str, flow: bool = False) -> str:
        if value == INHERIT:
            return "{inherit: true}" if flow else "inherit: true"
        plain = value and not (flow and any(c in value for c in ",[]{}"))
        if plain:
            try:
                plain = safe_load(value) == value and "\n" not in value
            except yaml.YAMLError:
                plain = False
        return value if plain else json.dumps(value, ensure_ascii=False)

    @staticmethod
    def flow_list(values) -> str:
        return "[" + ", ".join(_Document.scalar(v, flow=True) for v in values) + "]"

    def block_value(self, edit, key_column: int, unit: int) -> list[str]:
        """The lines of `key: value` for `edit`, the key at `key_column`."""
        pad = " " * key_column
        if isinstance(edit, SetScalar):
            return [f"{pad}{edit.key}: {self.scalar(edit.value)}"]
        if not edit.entries:
            return [f"{pad}{edit.key}: []"]
        dash = " " * (key_column + unit)
        return [f"{pad}{edit.key}:"] + [f"{dash}- {self.scalar(v)}" for v in edit.entries]

    # -- planning one edit --

    def plan(self, edit: Edit, mapping: dict) -> tuple[list[_Replacement], set[int]]:
        pairs = self.pairs()
        if isinstance(edit, SetId):
            return self.plan_id(edit, pairs), set()
        if isinstance(edit, RenameKey):
            return self.plan_rename(edit), set()
        if isinstance(edit, RemoveTop):
            return self.plan_remove_top(edit, pairs)
        if isinstance(edit, SetTop):
            return self.plan_set_top(edit, pairs), set()
        found = self.find(pairs, edit.section)
        if found is None:
            if isinstance(edit, Remove):
                raise _Refuse(f"`{edit.section}.{edit.key}` is not written in the file")
            unit = self.unit()
            at, lead = self.document_end()
            lines = [f"{edit.section}:"] + self.block_value(edit, unit, unit)
            return [_Replacement(at, at, lead + self.nl.join(lines) + self.nl)], set()
        sk, sv = found
        empty_braces = isinstance(sv, yaml.MappingNode) and sv.flow_style and not sv.value
        if self.is_null(sv) or empty_braces:          # `work:`, `work: ~`, `work: {}`
            if isinstance(edit, Remove):
                raise _Refuse(f"`{edit.section}.{edit.key}` is not written in the file")
            unit = self.unit()
            key_column = self.column(sk.start_mark.index) + unit
            lines = self.block_value(edit, key_column, unit)
            return self.fill_null(sk, sv, self.nl + self.nl.join(lines)), set()
        if not isinstance(sv, yaml.MappingNode):
            raise _Refuse(f"`{edit.section}` is not a mapping")
        if self.is_alias(sk, sv):
            raise _Refuse(f"`{edit.section}` is an alias")
        entry = self.find(sv.value, edit.key)
        if entry is None:
            if isinstance(edit, Remove):
                raise _Refuse(f"`{edit.section}.{edit.key}` is not written in the file")
            if sv.flow_style:
                raise _Refuse(f"`{edit.section}` is written inside braces")
            unit = self.unit(found)
            key_column = self.column(sv.value[0][0].start_mark.index)
            last_k, last_v = sv.value[-1]
            at = self.line_end(max(self.end_of(last_v), last_k.end_mark.index) - 1)
            lines = self.block_value(edit, key_column, unit)
            return [_Replacement(at, at, self.nl + self.nl.join(lines))], set()
        k, v = entry
        if self.is_alias(k, v):
            raise _Refuse(f"`{edit.section}.{edit.key}` is an alias")
        if isinstance(edit, Remove):
            if sv.flow_style:
                raise _Refuse(f"`{edit.section}` is written inside braces")
            return self.plan_remove(sk, sv, k, v)
        if self.is_null(v):
            if isinstance(edit, SetScalar):
                lead = " " if v.start_mark.index == v.end_mark.index else ""
                return self.fill_null(k, v, lead + self.scalar(edit.value), inline=True), set()
            unit = self.unit(found)
            lines = self.block_value(edit, self.column(k.start_mark.index), unit)[1:]
            if not lines:
                lead = " " if v.start_mark.index == v.end_mark.index else ""
                return self.fill_null(k, v, lead + "[]", inline=True), set()
            return self.fill_null(k, v, self.nl + self.nl.join(lines)), set()
        if isinstance(edit, SetScalar):
            if not isinstance(v, yaml.ScalarNode):
                raise _Refuse(f"`{edit.section}.{edit.key}` is not a single value")
            if v.style in ("|", ">") or v.start_mark.line != v.end_mark.line:
                raise _Refuse(f"`{edit.section}.{edit.key}` spans more than one line")
            return [_Replacement(v.start_mark.index, v.end_mark.index,
                                 self.scalar(edit.value))], set()
        if not isinstance(v, yaml.SequenceNode):
            raise _Refuse(f"`{edit.section}.{edit.key}` is not a list")
        return self.plan_list(k, v, list(edit.entries))

    @staticmethod
    def is_null(node) -> bool:
        return isinstance(node, yaml.ScalarNode) and node.tag == "tag:yaml.org,2002:null"

    @staticmethod
    def is_alias(key, value) -> bool:
        return value.start_mark.index < key.end_mark.index

    def fill_null(self, key, value, text: str, inline: bool = False) -> list[_Replacement]:
        """Replace a null with `text`.

        A null written as nothing is filled at the end of the key's line, so a
        comment there stays on it (`inline` puts a scalar right after the colon
        instead, which keeps the comment after the value). An explicit `null` or
        `~` is removed and the new lines follow its line in the same way.
        """
        start, end = value.start_mark.index, value.end_mark.index
        if inline:
            return [_Replacement(start, end, text)]
        at = self.line_end(start)
        if start == end:
            return [_Replacement(at, at, text)]
        while self.text[start - 1] in " \t":      # `key: ~` → `key:`, not `key: `
            start -= 1
        return [_Replacement(start, end, ""), _Replacement(at, at, text)]

    def plan_id(self, edit: SetId, pairs) -> list[_Replacement]:
        found = self.find(pairs, "id")
        if found is not None:
            k, v = found
            if not self.is_null(v):
                raise _Refuse("the file already has an `id`")
            if v.start_mark.index == v.end_mark.index:
                return [_Replacement(v.start_mark.index, v.end_mark.index,
                                     " " + self.scalar(edit.value))]
            return [_Replacement(v.start_mark.index, v.end_mark.index,
                                 self.scalar(edit.value))]
        line = f"id: {self.scalar(edit.value)}"
        # Above the first key, except that `tcw-version` stays the first line
        # (TCW-106 Design 3.1): the id then goes above the key after it.
        rest = [pair for pair in pairs if pair[0].value != VERSION_KEY] \
            if pairs and pairs[0][0].value == VERSION_KEY else pairs
        if rest:
            at = self.line_start(rest[0][0].start_mark.index)
            return [_Replacement(at, at, line + self.nl)]
        at, lead = self.document_end()
        return [_Replacement(at, at, lead + line + self.nl)]

    def plan_rename(self, edit: RenameKey) -> list[_Replacement]:
        """The key's own characters, its quoting kept."""
        held = self.root
        for part in edit.path[:-1]:
            if isinstance(part, int):
                if not isinstance(held, yaml.SequenceNode) or \
                        not -len(held.value) <= part < len(held.value):
                    raise _Refuse(f"`{_dotted(edit.path)}` is not written in the file")
                held = held.value[part]
            else:
                if not isinstance(held, yaml.MappingNode):
                    raise _Refuse(f"`{_dotted(edit.path)}` is not written in the file")
                found = self.find(held.value, part)
                if found is None:
                    raise _Refuse(f"`{_dotted(edit.path)}` is not written in the file")
                held = found[1]
        if not isinstance(held, yaml.MappingNode):
            raise _Refuse(f"`{_dotted(edit.path[:-1])}` is not a mapping")
        found = self.find(held.value, edit.path[-1])
        if found is None:
            raise _Refuse(f"`{_dotted(edit.path)}` is not written in the file")
        key = found[0]
        if key.style == "'":
            new = "'" + edit.new.replace("'", "''") + "'"
        elif key.style == '"':
            new = json.dumps(edit.new, ensure_ascii=False)
        else:
            new = self.scalar(edit.new)
        return [_Replacement(key.start_mark.index, key.end_mark.index, new)]

    def block_span(self, k, v) -> tuple[int, int]:
        """From the start of key `k`'s line to the end of its value's last line."""
        return (self.line_start(k.start_mark.index),
                self.next_line(max(self.end_of(v), k.end_mark.index) - 1))

    def plan_remove_top(self, edit: RemoveTop, pairs) -> tuple[list[_Replacement], set[int]]:
        """The key's whole block. Its comments may go; an anchor it defines
        may go only when nothing outside the block refers to it."""
        found = self.find(pairs, edit.key)
        if found is None:
            raise _Refuse(f"`{edit.key}` is not written in the file")
        k, v = found
        if self.is_alias(k, v):
            raise _Refuse(f"`{edit.key}` is an alias")
        start, end = self.block_span(k, v)
        if edit.comments:
            lead = self.lead_comments(k)
            start = self.line_start(lead[0]) if lead else start
            end = self.block_tail(k, v)
        defined = {at: name for at, name in self.anchor_names.items() if start <= at < end}
        for at, name in self.aliases:
            if name in defined.values() and not start <= at < end:
                raise _Refuse(f"`{edit.key}` defines the anchor `&{name}`, which a key "
                              f"outside it refers to")
        return [_Replacement(start, end, "")], set(self.comments_in(start, end)) | set(defined)

    def render_top(self, edit: SetTop) -> str:
        """`key: value` in TCW's usual block style, in the file's line
        breaks, with the edit's comments."""
        def dump(value) -> str:
            return yaml.safe_dump(value, sort_keys=False, allow_unicode=True,
                                  default_flow_style=False, width=float("inf"))
        def lines(comments) -> str:
            return "".join(f"{comment}\n" for comment in comments)
        if any(edit.above):
            text = f"{edit.key}:\n" + "".join(
                lines(comments) + dump([item])
                for item, comments in zip(edit.value, edit.above, strict=True))
        else:
            text = dump({edit.key: edit.value})
        return (lines(edit.lead) + text).replace("\n", self.nl)

    def plan_set_top(self, edit: SetTop, pairs) -> list[_Replacement]:
        block = self.render_top(edit)
        found = self.find(pairs, edit.key)
        if found is not None:
            k, v = found
            start, end = self.block_span(k, v)
            if self.is_alias(k, v) or self.comments_in(start, end):
                raise _Refuse(f"`{edit.key}` is already written, with comments or an alias")
            if end == len(self.text) and not self.text.endswith("\n"):
                block = block[:-len(self.nl)]
            return [_Replacement(start, end, block)]
        anchor = self.find(pairs, edit.after) if edit.after else None
        if anchor is None:
            at, lead = self.document_end()
            return [_Replacement(at, at, lead + block)]
        at = self.block_span(*anchor)[1]
        if at == len(self.text) and not self.text.endswith("\n"):
            return [_Replacement(at, at, self.nl + block)]
        return [_Replacement(at, at, block)]

    def plan_remove(self, sk, sv, k, v) -> tuple[list[_Replacement], set[int]]:
        """Delete the key's lines, and the section's line when it is left empty.
        The comments this may take are the ones on those lines themselves."""
        start = self.line_start(k.start_mark.index)
        last = max(self.end_of(v), k.end_mark.index) - 1
        end = self.next_line(last)
        allowed = set(self.comments_in(start, self.next_line(k.start_mark.index)))
        if isinstance(v, yaml.SequenceNode) and not v.flow_style:
            for item in v.value:
                allowed |= set(self.comments_in(item.start_mark.index,
                                                self.next_line(item.start_mark.index)))
        made = [_Replacement(start, end, "")]
        if len(sv.value) == 1:
            s_start = self.line_start(sk.start_mark.index)
            s_end = self.next_line(sk.start_mark.index)
            allowed |= set(self.comments_in(s_start, s_end))
            made.insert(0, _Replacement(s_start, s_end, ""))
        return made, allowed

    @staticmethod
    def is_inherit(entry) -> bool:
        """A list entry that is exactly `inherit: true`."""
        return (isinstance(entry, yaml.MappingNode) and len(entry.value) == 1
                and isinstance(entry.value[0][0], yaml.ScalarNode)
                and entry.value[0][0].value == "inherit"
                and isinstance(entry.value[0][1], yaml.ScalarNode)
                and entry.value[0][1].tag == "tag:yaml.org,2002:bool"
                and entry.value[0][1].value.lower() == "true")

    @classmethod
    def token(cls, entry) -> str:
        return INHERIT if cls.is_inherit(entry) else entry.value

    @classmethod
    def last_line(cls, entry) -> int:
        """The line an entry ends on: a block mapping's own end mark is on the
        next line, so an `inherit: true` entry ends where its value does."""
        if isinstance(entry, yaml.MappingNode):
            return entry.value[-1][1].end_mark.line
        return entry.end_mark.line

    def plan_list(self, k, v, new: list[str]) -> tuple[list[_Replacement], set[int]]:
        items = v.value
        if any(not isinstance(i, yaml.ScalarNode) for i in items[1:]) or (
                items and not isinstance(items[0], yaml.ScalarNode)
                and not self.is_inherit(items[0])):
            raise _Refuse("the list holds something other than plain values")
        old = [self.token(i) for i in items]
        shared_old = [x for x in old if x in new]
        shared_new = [x for x in new if x in old]
        incremental = (len(set(old)) == len(old) and len(set(new)) == len(new)
                       and shared_old == shared_new)
        start, end = v.start_mark.index, self.end_of(v)
        if v.flow_style:
            if v.start_mark.line != v.end_mark.line:
                if self.comments_in(start, end):
                    raise _Refuse("the list spans several lines and holds comments")
                return [_Replacement(start, end, self.flow_list(new))], set()
            return [self.replace_flow(v, new)], set()
        if any(i.start_mark.line != self.last_line(i) for i in items):
            raise _Refuse("an item of the list spans more than one line")
        prefixes = [self.text[self.line_start(i.start_mark.index):i.start_mark.index]
                    for i in items]
        if any(not re.fullmatch(r"[ \t]*-[ \t]+", p) for p in prefixes):
            raise _Refuse("the list is not one item per line")
        if not new:
            colon = self.text.index(":", k.end_mark.index)
            span_end = self.line_end(items[-1].start_mark.index)
            allowed = {c for i in items
                       for c in self.comments_in(i.start_mark.index,
                                                 self.next_line(i.start_mark.index))}
            return [_Replacement(colon + 1, span_end, " []")], allowed
        dash = prefixes[0]
        if not incremental:
            first = self.line_start(items[0].start_mark.index)
            last = self.line_end(items[-1].start_mark.index)
            if self.comments_in(first, last):
                raise _Refuse("the list is being reordered and holds comments")
            body = self.nl.join(dash + self.scalar(x) for x in new)
            return [_Replacement(first, last, body)], set()
        made, allowed = [], set()
        by_value = dict(zip(old, items))
        for item in items:
            if self.token(item) not in new:
                s = self.line_start(item.start_mark.index)
                e = self.next_line(item.start_mark.index)
                made.append(_Replacement(s, e, ""))
                allowed |= set(self.comments_in(s, e))
        survivors = [by_value[x] for x in shared_new]
        after = None
        for x in new:
            if x in by_value:
                after = by_value[x]
                continue
            line = dash + self.scalar(x)
            if after is None:
                target = survivors[0] if survivors else items[0]
                at = self.line_start(target.start_mark.index)
                made.append(_Replacement(at, at, line + self.nl))
            else:
                at = self.next_line(after.start_mark.index)
                if at == len(self.text) and not self.text.endswith("\n"):
                    made.append(_Replacement(at, at, self.nl + line))
                else:
                    made.append(_Replacement(at, at, line + self.nl))
        return made, allowed

    def replace_flow(self, v, new: list[str]) -> _Replacement:
        """A one-line flow list, keeping each surviving item's own spelling and
        the list's own spacing."""
        start, end = v.start_mark.index, v.end_mark.index
        items = v.value
        if not new:
            return _Replacement(start, end, "[]")
        spelled = {self.token(i): self.text[i.start_mark.index:i.end_mark.index]
                   for i in items}
        if items:
            head = self.text[start:items[0].start_mark.index]
            tail = self.text[items[-1].end_mark.index:end]
            sep = (self.text[items[0].end_mark.index:items[1].start_mark.index]
                   if len(items) > 1 else ", ")
        else:
            head, tail, sep = "[", "]", ", "
        body = sep.join(spelled.get(x) or self.scalar(x, flow=True) for x in new)
        return _Replacement(start, end, head + body + tail)


# ── verification ────────────────────────────────────────────────────────────

def _verify(path: Path, original: str, new: str, replacements: list[_Replacement],
            allowed: set[int], target: dict, *, instruction: str,
            headline: str = "cannot change it") -> None:
    """Refuse unless `new` means `target`, and `replacements` touch no anchor
    and no comment outside `allowed`.

    The first step walks `new` against `original`, checking that every stretch
    between replacements is carried over unchanged. It uses the replacements'
    own lengths to find those stretches, so it catches a slip in `_assemble`,
    not a replacement whose text is wrong; the meaning check and the anchor
    and comment checks are what catch that.
    """
    def refuse(why: str, advice: str = instruction):
        raise ConfigEditRefused(
            f"{path_text(path)}: {headline} without rewriting the file, which would "
            f"lose its comments and formatting ({why}); {advice}")

    cursor_old = cursor_new = 0
    for r in sorted(replacements, key=lambda r: (r.start, r.end)):
        kept = original[cursor_old:r.start]
        if new[cursor_new:cursor_new + len(kept)] != kept:
            refuse("text outside the change would differ")
        cursor_new += len(kept) + len(r.text)
        cursor_old = r.end
    if new[cursor_new:] != original[cursor_old:]:
        refuse("text outside the change would differ")
    doc = _Document(original)
    for r in replacements:
        if any(r.start <= a < r.end and a not in allowed for a in doc.anchors):
            # Setting the value by hand would break the aliases the same way.
            refuse("the change would edit an anchor that other keys may refer to",
                   "first change the aliases (`*name`) that refer to it into plain "
                   "values, or move the anchor (`&name`) onto one of them, then run "
                   "the command again")
        if [c for c in doc.comments_in(r.start, r.end) if c not in allowed]:
            refuse("the change would delete a comment")
    try:
        result = _load(new) or {}          # nothing left at all reads as `{}`
    except yaml.YAMLError:
        refuse("the result would not parse")
    if result != target:
        refuse("the result would not mean what was intended")


# ── messages ────────────────────────────────────────────────────────────────

def _flow(edit) -> str:
    if isinstance(edit, SetTop):
        return json.dumps(edit.value, ensure_ascii=False)
    if isinstance(edit, SetList):
        return _Document.flow_list(edit.entries)
    return _Document.scalar(edit.value, flow=True)


def _section_shape(doc: _Document, section: str) -> str:
    """'absent', 'braces', 'block' or 'other' — what the file holds for `section`."""
    try:
        found = doc.find(doc.pairs(), section)
    except _Refuse:
        return "other"
    if found is None:
        return "absent"
    value = found[1]
    if isinstance(value, yaml.MappingNode):
        return "braces" if value.flow_style else "block"
    return "block" if doc.is_null(value) else "other"


def _instruction(edit: Edit, doc: _Document | None, mapping: dict) -> str:
    if isinstance(edit, RenameKey):
        return (f"edit it by hand: rename the key `{_dotted(edit.path)}` to "
                f"`{edit.new}`, keeping its value")
    if isinstance(edit, RemoveTop):
        return f"edit it by hand: delete the top-level `{edit.key}` key and everything under it"
    if isinstance(edit, SetTop):
        return f"edit it by hand: set the top-level key `{edit.key}` to `{_flow(edit)}`"
    if isinstance(edit, SetId):
        return f"edit it by hand so it has the top-level key `id: {_Document.scalar(edit.value)}`"
    shape = _section_shape(doc, edit.section)
    section = mapping.get(edit.section)
    if shape == "other" and doc.root is not None and doc.root.flow_style:
        value = "(delete it)" if isinstance(edit, Remove) else f"`{_flow(edit)}`"
        return (f"edit it by hand: the file is one `{{…}}` mapping, so change "
                f"`{edit.section}.{edit.key}` inside it to {value}")
    if isinstance(edit, Remove):
        others = isinstance(section, dict) and len(section) > 1
        text = (f"edit it by hand: delete the `{edit.key}` key and its value from the "
                f"`{edit.section}` section, leaving its other keys")
        return text if others else text + f", then the now-empty `{edit.section}` line"
    line = f"{edit.key}: {_flow(edit)}"
    if shape == "braces":
        present = isinstance(section, dict) and edit.key in section
        if present:
            return (f"edit it by hand: inside the braces of `{edit.section}: {{…}}`, "
                    f"change `{edit.key}` to `{_flow(edit)}`")
        return (f"edit it by hand: inside the braces of `{edit.section}: {{…}}`, "
                f"add `, {line}`")
    if shape == "absent":
        return (f"edit it by hand: add this at the end of the file:\n"
                f"{edit.section}:\n  {line}")
    return (f"edit it by hand: under the existing `{edit.section}` section "
            f"(do not add a second one), set `{line}`")


def _what(edit: Edit, mapping: dict) -> str:
    """'add taxonomy.extends', 'remove work.tags', 'set id' — for a headline."""
    if isinstance(edit, SetId):
        return "set id"
    if isinstance(edit, RenameKey):
        return f"rename {_dotted(edit.path)}"
    if isinstance(edit, RemoveTop):
        return f"remove {edit.key}"
    if isinstance(edit, SetTop):
        return f"{'change' if edit.key in mapping else 'add'} {edit.key}"
    section = mapping.get(edit.section)
    present = isinstance(section, dict) and edit.key in section
    verb = "remove" if isinstance(edit, Remove) else ("change" if present else "add")
    return f"{verb} {edit.section}.{edit.key}"


def _message(path: Path, edit: Edit, doc: _Document, mapping: dict, why: str) -> str:
    return (f"{path_text(path)}: cannot {_what(edit, mapping)} without rewriting the file, which would "
            f"lose its comments and formatting ({why}); "
            f"{_instruction(edit, doc, mapping)}")
