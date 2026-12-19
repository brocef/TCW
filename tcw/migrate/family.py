"""The active project's related projects, read in either format and never
written (TCW-116 Design 1.3, 6.1, 6.5, 6.6; plan Step 16).

3.x found a related project through the `projects:` entries of the projects
around it (`legacy.locate_3x`), and 4.0 will find it through the manifests a
migration writes and its search. A migration needs to know where each one is
for every entry it converts, and needs its content only for some
conversions: telling E1 from E4, resolving an override pointer into it, or
finding the owner of a bare reference. So a related project is placed
without being read, and read only when a conversion asks for it
(`Family.member`); one that is asked for and is not on this machine is B5,
with Design 6.5's message.

A related project still in 3.x form is read as 3.x read it; one already
migrated is read as it is now. The 4.0 links a 3.x one will have once it is
migrated are `Family.predicted`, which `config.predict_links` fills.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from tcw.migrate import legacy
from tcw.migrate.legacy import Relation3, RepoDecl3
from tcw.migrate.model import Blocker
from tcw.project_files import SENTINEL, VERSION_KEY, declares_project, without_version
from tcw.output import path_text


@dataclass
class Member:
    """One project of the family as a migration reads it: its folder, its
    format, and its shared configuration (`raw`, without the version line of
    a 4.0 file)."""

    id: str
    folder: Path
    form: str                       # "3.x" or "4.0"
    raw: dict
    how: str                        # how it was placed: active, locator, ...

    @property
    def three_x(self) -> bool:
        return self.form == "3.x"

    def relations(self) -> list[Relation3]:
        """Its 3.x `projects:` entries; none for a 4.0 project."""
        return legacy.relations_3x(self.raw, ".")[0] if self.three_x else []


@dataclass(frozen=True)
class Placed:
    """Where a related project is, on this machine or not: the folder 3.x
    placed it at, how, the entry that named it and the project whose entry
    it is."""

    id: str
    folder: Path
    how: str                        # locator, repository, variable, absent or conflict
    relation: Relation3
    declared_by: str

    @property
    def here(self) -> bool:
        """Whether it is on this machine where it was placed: not `absent`,
        and not `conflict`, a project B20 names (TCW-166)."""
        return self.how not in ("absent", "conflict")


def absent_project_message(project: str, folder: Path,
                           repository: RepoDecl3 | None) -> str:
    """Design 6.5's B5 message for a related project this run must read and
    that is not on this machine. Every command but `tcw migrate` is refused
    in a 3.x project, `tcw project provision` included, so the fetch is
    spelled out as the clone itself, and `tcw project provision` is named
    for after the migration (Decided 23)."""
    if repository is not None:
        source = repository.url + (f" (at {repository.ref})" if repository.ref else "")
        fetch = f"fetch it with 'git clone {source} {path_text(folder)}'"
    else:
        fetch = f"put the project at {path_text(folder)}"
    return (f"project '{project}' is not on this machine, and this run must read it; "
            f"{fetch}, then run 'tcw migrate' again; once this project is migrated, "
            f"'tcw project provision' fetches every related project its manifests name")


def read_member(project_id: str, folder: Path, how: str) -> Member | None:
    """The project at `folder` in whichever form it is in, or None when it
    holds neither form. A 3.x project is read by `legacy.read_3x_layers`, a
    4.0 one by its `.tcw/tcw-config.yaml`."""
    if (folder / legacy.ROOT_CONFIG).is_file():
        layers = legacy.read_3x_layers(folder)
        return Member(project_id, folder, "3.x", layers.shared.data or {}, how)
    if (folder / SENTINEL).is_file():
        layer = legacy.read_layer_3x(folder / SENTINEL, "shared")
        data = layer.data or {}
        if VERSION_KEY not in data:
            return Member(project_id, folder, "3.x", data, how)
        return Member(project_id, folder, "4.0", without_version(data), how)
    return None


@dataclass(frozen=True)
class _Answer4:
    """Where a project a migrated member names is, as TCW 4 would answer it
    asked from that member (TCW-166 Design 2): the folder, how (`manifest`,
    `search`, `absent` or `conflict`), and the step that decided (1, the
    member's own manifests; 2, another manifest of its family; 0, neither)."""

    folder: Path
    how: str
    step: int


@dataclass
class Family:
    """The active project and what it can learn of its related projects."""

    active: Member
    placed: dict[str, Placed] = field(default_factory=dict)
    #: The projects above an `upstream` one that 3.x's walk did not find on
    #: this machine and 4.0's does (`_walk_above`): for predictions (`quiet`)
    #: and for where one is (`found`), never for a conversion that must read
    #: the project (`member`).
    above: dict[str, Placed] = field(default_factory=dict)
    #: The projects `_walk_above` did not reach either.
    _nowhere: set = field(default_factory=set, repr=False)
    read: dict[str, Member] = field(default_factory=dict)
    blockers: list[Blocker] = field(default_factory=list)
    #: The 4.0 parent links each 3.x project of the family will have once it
    #: is migrated, by ID (Design 6.1); `config.predict_links` fills it.
    predicted: dict[str, list] = field(default_factory=dict)
    #: The 4.0 projects read, in the order read: TCW 4's "read so far",
    #: which decides whose manifests a lookup consults (TCW-166 Design 2).
    order: list[str] = field(default_factory=list)
    #: Each answer given for a project a migrated member names, by
    #: `_question`, kept for the run as TCW 4 keeps its own.
    answers: dict[tuple[str, str, Any], _Answer4] = field(default_factory=dict)
    #: How many projects of `order` were read when each question was first
    #: asked.
    _read_then: dict = field(default_factory=dict, repr=False)
    _climbed: set = field(default_factory=set, repr=False)
    #: Each migrated member whose links were placed, with the IDs it names:
    #: what `_settle` was asked, asked again when more projects are placed.
    _asked: dict = field(default_factory=dict, repr=False)
    #: Whether a walk has gone to its end, past every relative it can reach.
    _heard_all: bool = field(default=False, repr=False)
    _conflicts: dict = field(default_factory=dict, repr=False)
    _told: set = field(default_factory=set, repr=False)
    _manifests: dict = field(default_factory=dict, repr=False)
    _peeked: dict = field(default_factory=dict, repr=False)

    def place(self, project_id: str) -> Placed | None:
        """Where a project the active project's entries name is, without
        reading it; None for an ID no entry names."""
        return self.placed.get(project_id)

    def found(self, project_id: str) -> Placed | None:
        """Where the run found a project it read, or else `place`."""
        return self.above.get(project_id) or self.placed.get(project_id)

    def far(self, project_id: str) -> bool:
        """Whether 3.x's walk does not reach `project_id`, and this run knows
        of it, or of its absence, only to predict what TCW 4 will read."""
        return project_id != self.active.id and (
            project_id in self.above or project_id not in self.placed)

    def member(self, project_id: str, why: str, where: str) -> Member | None:
        """The related project `project_id`, read, for a conversion that must
        read it (`why`, the conversion's code; `where`, the file it is in).
        A project that is placed but not here, or that holds no project, is
        B5, recorded once; one that no entry names and the 3.x graph does not
        reach is None, which the caller reports, as is one B20 names, whose
        blocker is already recorded."""
        if project_id == self.active.id:
            return self.active
        placed = self._place(project_id)
        if placed is not None and placed.how == "conflict":
            self._recall_conflict(placed)
            return None
        if placed is None:                  # at most read for a prediction (`quiet`)
            return None
        found = self._read_at(placed) if placed.here else None
        if found is None:
            self._absent(placed, why, where)
        return found

    def quiet(self, project_id: str) -> Member | None:
        """`member` for a reading that can go without: the project read when
        it is here, else None, with no B5. Why a project is not placed is
        recorded only where TCW 4 will meet the same conflict (`_stops`).
        This one also finds a project 3.x did not reach and 4.0 will."""
        if project_id == self.active.id:
            return self.active
        placed = self._place(project_id)
        if placed is None or not self._settled(placed) and placed.how != "conflict":
            placed = self._walk_above(project_id) or placed
        if placed is not None and placed.how == "conflict":
            if self._stops(self._question_of(placed)):
                self._recall_conflict(placed)
            return None
        return self._read_at(placed) if placed is not None and placed.here else None

    def _read_at(self, placed: Placed) -> Member | None:
        """The project in the folder `placed` names, read once. A copy of it
        read elsewhere, on the way up from another project (`_climb`), gives
        way to it."""
        found = self.read.get(placed.id)
        if found is None or _identity(found.folder) != _identity(placed.folder):
            found = read_member(placed.id, placed.folder, placed.how)
            if found is not None:
                self._keep(found)
        return found

    def base_of(self, placed: Placed) -> Path:
        """The folder of the project whose entry placed `placed`."""
        if placed.declared_by == self.active.id:
            return self.active.folder
        declarer = self.read.get(placed.declared_by)
        return declarer.folder if declarer is not None else self.active.folder

    def _keep(self, member: Member) -> None:
        """`member` read, and, when it is 4.0, one more project whose
        manifests a later lookup consults."""
        self.read[member.id] = member
        if not member.three_x and member.id not in self.order:
            self.order.append(member.id)

    def _recall_conflict(self, placed: Placed) -> None:
        """B20 for `placed`, a project B20 names, recorded again when it is
        no longer in `blockers`: a caller that sets `blockers` back to an
        earlier list (a conversion run again, as TCW-165's rounds do) and
        then reads the project finds its placement kept, runs no walk, and
        must still be told why it is not placed (TCW-166 review round 1)."""
        blocker = self._conflicts.get(self._question_of(placed))
        if blocker is not None and blocker not in self.blockers:
            self.blockers.append(blocker)

    def _absent(self, placed: Placed, why: str, where: str) -> None:
        detail = absent_project_message(placed.id, placed.folder,
                                        placed.relation.repository)
        blocker = Blocker("B5", where, f"{why}: {detail}",
                          "fetch the project as the line says, then run 'tcw migrate' again")
        if blocker not in self.blockers:
            self.blockers.append(blocker)

    def _place(self, project_id: str) -> Placed | None:
        """Where `project_id` is, asked again while that is not settled. One
        found nowhere stays so once a walk has heard every relative; a
        conflict is asked again for its blocker (`_walk_to`)."""
        placed = self.placed.get(project_id)
        if placed is not None and (self._settled(placed) or (
                placed.how == "absent" and self._heard_all)):
            return placed
        return self._walk_to(project_id)

    def _settled(self, placed: Placed) -> bool:
        """Whether no other relative's answer takes the place of `placed`: it
        is here, or the active project's own entry names it, which decides
        even when its folder holds nothing. A relative that cannot place a
        project (`conflict`, TCW-261), or finds it nowhere (`absent`,
        TCW-221), is heard only until another one places it."""
        return placed.here or placed.declared_by == self.active.id

    def _walk_to(self, project_id: str) -> Placed | None:
        """`_walk`, then each conflict met so far that stops the run
        whoever needs the project (`_stops`) recorded. Any other is recorded
        only when the conversion must read the project (`member`): TCW 4
        never asks for it (TCW-261). A caller that sets `blockers` back to
        an earlier list (a conversion run again) gets them back here."""
        before = {pid for pid, p in self.placed.items() if p.here}
        placed = self._walk(project_id)
        if any(p.here and pid not in before for pid, p in self.placed.items()):
            # A project placed only now may hold an entry for one that was
            # looked for earlier: the order of the walk must not decide
            # (TCW-221).
            for member, named, anchors in list(self._asked.values()):
                self._settle(member, named, anchors)
        for key, blocker in self._conflicts.items():
            if blocker not in self.blockers and self._stops(key):
                self.blockers.append(blocker)
        return placed

    def _stops(self, key: tuple[str, str, Any]) -> bool:
        """Whether the conflict kept under `key` (`_question`) stops the run
        even when nothing needs the project: it does not depend on who asks
        (`_told`), or TCW 4 will follow that link. It follows none from a
        copy of the asker in another folder than the family's."""
        named, asker, folder = key
        if key in self._told:
            return True
        placed = self.placed.get(asker)
        return self._followed(asker, named) and (
            placed is None or not placed.here or _identity(placed.folder) == folder)

    def _question_of(self, placed: Placed) -> tuple[str, str, Any]:
        """The question whose answer is `placed`."""
        return placed.id, placed.declared_by, _identity(self.base_of(placed))

    def _followed(self, asker: str, named: str) -> bool:
        """Whether TCW 4, run in the active project once it is migrated,
        follows the link from `asker` to `named`: up, the parents of the
        active project and of its ancestors (`_walk_up`); down, its children
        and theirs (`_walk_down`)."""
        return any(asker in self._reached(links) and named in links(asker)
                   for links in (self._parents_of, self._children_of))

    def _parents_of(self, project_id: str) -> list[str]:
        return [link.id for link in self._links_of(project_id)]

    def _children_of(self, project_id: str) -> list[str]:
        member = self.active if project_id == self.active.id else self.read.get(project_id)
        if member is None:
            return []
        return [r.id for r in member.relations() if r.kind == "children"] \
            if member.three_x else _named_4(member)[1]

    def _read_too(self, member: Member, others: list[Member]) -> list[Member]:
        """Those of `others` that TCW 4, run in the active project, reads when
        it reads `member`: the projects above the active one and its children
        and theirs (TCW-264). All of them when it does not read `member`."""
        read = self._reached(self._parents_of) | self._reached(self._children_of)
        return [o for o in others if o.id in read] if member.id in read else others

    def _reached(self, links) -> set[str]:
        """The active project and every one reached from it by `links`
        (`_parents_of` or `_children_of`)."""
        seen, queue = {self.active.id}, [self.active.id]
        while queue:
            new = set(links(queue.pop())) - seen
            seen |= new
            queue += new
        return seen

    def _walk(self, project_id: str) -> Placed | None:
        """3.x's registry walk (`_visit` and `_follow_edges`,
        `tcw/store/project.py:476-551` at v3.0.2), made only as far as it
        takes to reach `project_id`: from each project reached across a
        `parent` or `children` entry, every entry it holds; from one reached
        across an `upstream` entry, nothing. Each project the walk passes
        through is read. The first entry that places a project is kept; one
        that does not is kept only while no other does (`_settled`)."""
        from tcw.store.project import worktree_anchors
        anchors = worktree_anchors(self.active.folder)
        for parent in map(self.placed.get, self._parents_of(self.active.id)):
            # TCW 4 walks up before it reads a child, and what it is told
            # there stands (TCW-264).
            member = self._read_at(parent) if parent is not None and parent.here else None
            if member is not None and not member.three_x:
                self._climb(member, anchors)
        frontier = [p for p in self.placed.values() if p.relation.kind != "upstream"]
        seen = {self.active.id, *(i for i, p in self.placed.items() if self._settled(p))}
        while frontier:
            step = frontier.pop(0)
            if not step.here:
                continue
            member = self._read_at(step)
            if member is None:
                continue
            for relation, folder, how in self._edges(member, anchors):
                if relation.id in seen:
                    continue
                placed = Placed(relation.id, folder, how, relation, member.id)
                if not placed.here:
                    self.placed.setdefault(relation.id, placed)
                    continue
                seen.add(relation.id)
                self.placed[relation.id] = placed
                if relation.id == project_id:
                    return placed
                if relation.kind != "upstream":
                    frontier.append(placed)
        self._heard_all = True
        return self.placed.get(project_id)

    def _walk_above(self, project_id: str) -> Placed | None:
        """`project_id`, placed past the end of 3.x's walk: from each project
        that walk reached across an `upstream` entry, the projects it will
        have as parents on 4.0, and theirs, only as far as it takes. An
        `upstream` entry becomes a parent link, so 4.0 reads them, and a load
        order is wrong without them (TCW-211). Children are not looked at:
        4.0 follows a project above the active one only further up. An entry
        whose folder holds nothing leaves the project to the next one that
        names it, as in `_walk`. A parent already placed across an `upstream`
        entry, by a child's say, is followed too when it is met.

        The projects above the active one are gone through first, as 4.0
        does. What is above the others, such as a child's upstreams, counts
        for the load order of the child. 4.0 does not look there when it
        reads the active project. So a project that is above the active one,
        and that those first projects do not find, is not here, whoever else
        places it."""
        from tcw.store.project import worktree_anchors
        if project_id in self.above:
            return self.above[project_id]
        if project_id in self._nowhere:
            return None
        anchors = worktree_anchors(self.active.folder)
        for first in (True, False):
            ancestors = self._reached(self._parents_of)
            frontier = [p for p in (*self.placed.values(), *self.above.values())
                        if p.here and (p.relation.kind == "upstream" or p.id in self.above)
                        and (p.id in ancestors) == first]
            met = {p.id for p in frontier}
            while frontier:
                step = frontier.pop(0)
                member = self._read_at(step)
                if member is None:
                    continue
                links = {link.id for link in self._links_of(step.id)} - {self.active.id}
                for relation, folder, how in self._edges(member, anchors):
                    if relation.id not in links or relation.id in met \
                            or not first and relation.id in ancestors:
                        continue
                    placed = self.above.get(relation.id) or self.placed.get(relation.id)
                    if placed is None or not self._settled(placed):
                        placed = Placed(relation.id, folder, how, relation, member.id)
                        if not placed.here:
                            continue
                        self.above[relation.id] = placed
                        if relation.id == project_id:
                            return placed
                    elif relation.id not in self.above and placed.relation.kind != "upstream":
                        continue            # the first walk went on from it
                    met.add(relation.id)
                    frontier.append(placed)
        self._nowhere.add(project_id)
        return None

    # ── A migrated member's relatives, placed as TCW 4 places them ──────────

    def _edges(self, member: Member, anchors: tuple[Path, Path] | None
               ) -> list[tuple[Relation3, Path, str]]:
        """Each project `member` names, with where it is: a 3.x project's
        `projects:` entries placed as 3.x placed them; a 4.0 project's
        `parents:` and `children:` placed as TCW 4 places them asked from it
        (`_answer`), a parent standing for a `parent` entry, every folder
        read through `anchors`, the active project's linked worktree. Its
        parents are answered first, in the order listed, each 4.0 one read,
        with its own parents, before the next, as TCW 4's walk up reads them
        (`_climb`)."""
        if member.three_x:
            return [(r, *legacy.locate_3x(member.folder, r)) for r in member.relations()]
        parents, children = _named_4(member)
        self._climb(member, anchors)
        for project_id in children:
            self._answer(project_id, member, anchors)
        self._settle(member, [*parents, *children], anchors)
        named = [("children", c) for c in children] + [("parent", p) for p in parents]
        out = []
        for kind, project_id in named:
            answer = self.answers[_question(project_id, member)]
            out.append((Relation3(kind, project_id), answer.folder, answer.how))
        return out

    def _climb(self, member: Member, anchors: tuple[Path, Path] | None) -> None:
        """TCW 4's walk up from the 4.0 `member` (`FsProjectRegistry._walk_up`):
        each parent in the order listed answered, and, when it is a 4.0
        project, read, with its own parents, before the next, whether or not
        it was read already. A 3.x one is not read: TCW 4 reads nothing of
        it, or above it."""
        key = (member.id, _identity(member.folder))
        if key in self._climbed:
            return
        self._climbed.add(key)
        for project_id in _named_4(member)[0]:
            answer = self._answer(project_id, member, anchors)
            if answer.how in ("absent", "conflict") or project_id == self.active.id:
                continue
            # A parent already read (by an earlier `member` or `quiet`) is
            # still climbed: TCW 4's walk up reads its parents however it
            # came to be read (TCW-166 review round 1, defect A).
            found = self.read.get(project_id)
            if found is None or _identity(found.folder) != _identity(answer.folder):
                found = read_member(project_id, answer.folder, answer.how)
            if found is None or found.three_x:
                continue
            if project_id not in self.read:
                self._keep(found)
            self._climb(found, anchors)

    def _answer(self, project_id: str, member: Member,
                anchors: tuple[Path, Path] | None) -> _Answer4:
        """Where `project_id` is, asked from the 4.0 `member`, by TCW 4's
        order (TCW-166 Design 2, `FsProjectRegistry._answer`): `member`'s own
        manifests; the manifests of its 4.0 ancestors and of the 4.0
        projects below it placed so far (`_could_consult`); the search; and, when
        the search finds nothing, the manifests reached in passing. The
        first entry decides even when its folder holds nothing; a folder
        holding the project in either form is accepted. Answered once for
        the run, as TCW 4 answers each question once per command."""
        key = _question(project_id, member)
        if key in self.answers:
            return self.answers[key]
        self._read_then[key] = len(self.order)
        answer = self._decide(project_id, member, anchors)
        self.answers[key] = answer
        return answer

    def _decide(self, project_id: str, member: Member,
                anchors: tuple[Path, Path] | None) -> _Answer4:
        if project_id == self.active.id:        # TCW 4 looks nowhere for it
            return _Answer4(self.active.folder, "search", 1)
        roots = self._read_too(member, self._could_consult(member, project_id))
        above = self._reached(self._parents_of)
        for step, root in enumerate([member, *roots]):
            layers = self._layers(root.folder, anchors)
            if layers.problem is not None:
                return self._manifest_unread(project_id, member, layers)
            # TCW 4 walks up before it reads any child, so when it asks for an
            # ancestor of the active project, no project below is read yet.
            # It checks the search's answer later against an entry there that
            # finds the project, and passes over one that is wrong
            # (`_recheck_search_answers`). The active project is 3.x, and its
            # own links are never placed here.
            later = member.id in above and root.id not in above
            if project_id in layers.refused:
                if later:
                    continue
                return self._entry_refused(project_id, member, *layers.refused[project_id])
            entries = _merged(layers.entries)
            if project_id in entries:
                folder, entry = entries[project_id]
                answer = _entry_answer(folder, 1 if step == 0 else 2)
                wrong = _wrong_holder(folder, project_id)
                if wrong is not None and later:
                    continue
                if wrong is not None:
                    return self._entry_refused(
                        project_id, member, entry.file,
                        f"entry for '{project_id}' places it at {path_text(folder)}, {wrong}")
                if step == 0:
                    return answer
                answer = self._agreed(project_id, member, answer, root.id, entry.file, anchors)
                # Compared again, as a search's answer is: TCW 4 has not read
                # this manifest when it asks.
                return replace(answer, step=0) if later and answer.how != "conflict" else answer
        found = search_4(member.folder, project_id, anchors)
        if len(found) == 1:
            return _Answer4(found[0], "search", 0)
        if not found:
            passing = self._in_passing(project_id, [member.folder, *(r.folder for r in roots)],
                                       anchors)
            if passing is not None:
                return passing
        return _Answer4(member.folder.parent / project_id, "absent", 0)

    def _entry_refused(self, project_id: str, member: Member, file: Path,
                       why: str) -> _Answer4:
        """B5 for a project whose deciding manifest entry TCW 4 refuses
        (`FsProjectRegistry._entry_answer`), since nothing else is asked then
        (TCW-261)."""
        return self._conflict(project_id, member, Blocker(
            "B5", str(file), why, "correct the entry, then run 'tcw migrate' again"), 1)

    def _agreed(self, project_id: str, member: Member, answer: _Answer4, holder: str,
                file: Path, anchors: tuple[Path, Path] | None) -> _Answer4:
        """`answer`, from the entry in `file`, a manifest of the project
        `holder`, when the search from `member` finds `project_id` nowhere
        else. Where it does, TCW 4 fails the lookup (`_search_conflict`): B20
        (TCW-261), unless the entry this run writes settles it first. Where
        TCW 4 does not ask this (`_stops`), the search's folder, as `_settle`
        leaves it."""
        match = self._clash(project_id, member, answer.folder, {holder}, anchors)
        if match is not None:
            refused = self._conflict(project_id, member, self._refused_choice(
                project_id, member, match, answer.folder, file), answer.step)
            return refused if self._stops(_question(project_id, member)) \
                else _Answer4(match, "search", 0)
        for match in search_4(member.folder, project_id, anchors):
            if self._disagrees(match, answer.folder):
                return _Answer4(match, "search", 0)
        return answer

    def _clash(self, project_id: str, member: Member, placed: Path, holders: set[str],
               anchors: tuple[Path, Path] | None) -> Path | None:
        """The folder where the search from `member` finds `project_id`, when
        TCW 4 refuses to choose between it and `placed`, where the manifests
        of `holders` have it; else None."""
        matches = [m for m in search_4(member.folder, project_id, anchors)
                   if _probe_4(m).kind == "project"]
        for match in matches:
            if self._disagrees(match, placed) and (
                    len(matches) > 1
                    or self._refuses(project_id, member, holders, match)):
                return match
        return None

    def _refuses(self, project_id: str, member: Member, holders: set[str],
                 found: Path) -> bool:
        """Whether TCW 4, run in the active project once it is migrated,
        meets the disagreement between `found`, where the search from `member`
        finds `project_id`, and a manifest of `holders` (TCW-264). It does not
        when it reads the active project's manifest first, and the entry this
        run writes there agrees with the search. C4 writes that entry also
        where the search from the active project finds the folder, since a
        manifest says otherwise (`config._overruled`)."""
        from tcw.store.project import family_order
        own = self.placed.get(project_id)
        if own is not None and self._settled(own):
            if not own.here or _identity(own.folder) != _identity(found):
                return True
        # Not placed yet: the answer asked for here is what will place it.
        if (own is None or own.declared_by != self.active.id) \
                and not self._extended_anew(project_id):
            return True
        read_order = [self.active.id, *self.order]
        above = member.id in self._reached(self._parents_of)
        if above:
            # TCW 4 has read only what this run had read when it asked, since
            # `_walk` climbs first, and it compares no answer of a manifest.
            # What it has read when it asks from a project below is not known.
            del read_order[1 + self._read_then[_question(project_id, member)]:]
        for pid in family_order(member.id, {p: self._links_of(p) for p in read_order}, read_order):
            if (pid in read_order or not above) and (pid == self.active.id or pid in holders):
                return pid != self.active.id
        return True

    def _extended_anew(self, project_id: str) -> bool:
        """Whether an `extends` of the active project names `project_id`, and
        none of its other parents passes it on already: C8 then makes it a
        parent (E4), and C4 gives it an entry. One that a parent passes on
        (E1) gets none. Which axes a link passes is not looked at, so one that
        leaves out the axis in question counts as passing it on."""
        from tcw.migrate.config import extended_by
        named = {pid for ids in extended_by(self.active.raw).values() for pid in ids}
        others = [r.id for r in self.active.relations() if r.kind == "parent"]
        return project_id in named and project_id not in self._reached(
            lambda pid: [*others, *(named - {project_id})] if pid == self.active.id
            else self._parents_of(pid))

    @staticmethod
    def _disagrees(found: Path, placed: Path) -> bool:
        """Whether TCW 4 refuses to choose between `found`, the search's
        folder, and `placed`, a manifest's. A copy still on 3.x is no match
        to its search."""
        from tcw.store.project import _same_place_in_two_checkouts
        return (_probe_4(found).kind == "project" and _identity(found) != _identity(placed)
                and not _same_place_in_two_checkouts(found, placed))

    @staticmethod
    def _refused_choice(project_id: str, member: Member, found: Path, placed: Path,
                        file: Path) -> Blocker:
        from tcw.project_files import MANIFEST
        return Blocker(
            "B20", str(member.folder / MANIFEST),
            f"project '{project_id}' is found at {path_text(found)} by the search from "
            f"{path_text(member.folder)}, and placed at {path_text(placed)} by "
            f"{path_text(file)}; TCW 4 refuses to choose",
            f"add an entry for '{project_id}' to {MANIFEST} in {path_text(member.folder)}, "
            f"which is read first, then run 'tcw migrate' again")

    def _conflict(self, project_id: str, member: Member, blocker: Blocker,
                  step: int) -> _Answer4:
        """`project_id` not placed, asked from `member`, for `blocker`'s
        reason, which `_walk_to` or `_recall_conflict` records."""
        self._conflicts[_question(project_id, member)] = blocker
        return _Answer4(member.folder.parent / project_id, "conflict", step)

    def _manifest_unread(self, project_id: str, member: Member,
                         layers: Layers4) -> _Answer4:
        """B5 for a project whose place a manifest with a problem decides:
        TCW 4 fails such a lookup, and what the mended file will say is not
        known. Not placed, as a project B20 names is not (TCW-218)."""
        blocker = Blocker(
            "B5", str(layers.file),
            f"{layers.problem}; until this manifest can be used, it is not known where the "
            f"projects are that '{member.id}' names",
            "mend what the line names, then run 'tcw migrate' again")
        self._told |= {_question(project_id, member)}     # TCW 4 reads it for any question
        return self._conflict(project_id, member, blocker, 1)

    def _in_passing(self, project_id: str, roots: list[Path],
                    anchors: tuple[Path, Path] | None) -> _Answer4 | None:
        """TCW 4's last step (`FsProjectRegistry._located_by`): the manifests
        of the projects the entries of `roots` place, then of those theirs
        place, breadth first, each project once, every entry of both
        manifests followed, and only into a folder holding its project as a
        4.0 project, the only kind TCW 4 reads. In those manifests, the
        personal one's entries before the shared one's, the first entry for
        `project_id` whose folder holds it as a 4.0 project decides; failing
        that, the first whose folder holds a 3.x copy of it, which a
        migration reads; failing that, the first naming a folder not on this
        machine. None when no entry there names it."""
        seen = {_identity(root) for root in roots}
        frontier = list(roots)
        copy = not_here = None
        while frontier:
            layer: list[Path] = []
            for root in frontier:
                for entries in self._layers(root, anchors).entries:
                    for entry_id, (folder, _) in entries.items():
                        if (_identity(folder) in seen
                                or not _holds_4(folder, entry_id)):
                            continue
                        seen.add(_identity(folder))
                        layer.append(folder)
                        for theirs in self._layers(folder, anchors).entries:
                            if project_id not in theirs:
                                continue
                            target = theirs[project_id][0]
                            if _holds_4(target, project_id):
                                return _Answer4(target, "manifest", 0)
                            if declared_id(target) == project_id:
                                copy = copy or _Answer4(target, "manifest", 0)
                            elif not_here is None and not _occupied(target):
                                not_here = _Answer4(target, "absent", 0)
            frontier = layer
        return copy or not_here

    def _links_of(self, project_id: str) -> list:
        """`project_id`'s parent links as TCW 4 will read them, as
        `load_order_of` takes them: a 4.0 project's own; a 3.x one's as
        `config.predict_links` predicts them, else each `parent` and
        `upstream` entry, which C3 makes a parent link, and each project its
        `extends` entries name, which C8 makes one: what is asked before the
        prediction is answered as after it (TCW-221)."""
        from tcw.store.base import ParentLink
        member = self.active if project_id == self.active.id else (
            self.read.get(project_id) or self._peeked.get(project_id))
        if member is None:
            return []
        if not member.three_x:
            return [ParentLink(pid) for pid in _named_4(member)[0]]
        if project_id in self.predicted:
            return [ParentLink(link.id) for link in self.predicted[project_id]]
        from tcw.migrate.config import extended_by
        named = [r.id for r in member.relations() if r.kind in ("parent", "upstream")]
        named += [pid for ids in extended_by(member.raw).values() for pid in ids]
        return [ParentLink(pid) for pid in dict.fromkeys(named)]

    def _settle(self, member: Member, named: list[str],
                anchors: tuple[Path, Path] | None) -> None:
        """B20 (TCW-166 Design 2): for each project `member` names that its
        own manifests do not place, whether two manifests TCW 4 could read
        before its search, those of `member`'s 4.0 ancestors and of the 4.0
        projects below it among the projects placed so far, place it at two
        folders that each hold it. Which of them TCW 4 uses then depends on
        the order it happens to read them in, which this run cannot know, so
        the project is not placed and the run stops. Nor is it where the
        search answered, and one of those manifests places the project where
        TCW 4 refuses to choose (`_clash`), as it checks its search's answers
        again once it has read the family (TCW-264); where TCW 4 does not ask
        this (`_stops`), the project stays where the search found it. Asked
        again by `_walk_to` when more projects are placed."""
        from tcw.project_files import MANIFEST
        self._asked[(member.id, _identity(member.folder))] = (member, named, anchors)
        for project_id in named:
            key = _question(project_id, member)
            answer = self.answers[key]
            if answer.step == 1:
                continue
            holders: dict[Any, tuple[Path, Any]] = {}
            entered: list[tuple[str, Path, Any]] = []
            others = self._could_consult(member, project_id)
            read_too = {other.id for other in self._read_too(member, others)}
            for other in others:
                entries = self._entries(other.folder, anchors)
                if project_id not in entries:
                    continue
                folder, entry = entries[project_id]
                held = declared_id(folder) == project_id
                if other.id in read_too and (held or not _occupied(folder)):
                    entered.append((other.id, folder, entry.file))
                if held:
                    # Of several manifests that place it there, the same one
                    # is named whichever was read first.
                    holders[_identity(folder)] = min(
                        (folder, entry.file), holders.get(_identity(folder), (folder, entry.file)),
                        key=lambda h: str(h[1]))
            places = sorted(holders.values(), key=lambda h: (str(h[1]), str(h[0])))
            if len(places) > 1:
                self._told |= {key}
                (one, by_one), (two, by_two) = places[:2]
                blocker = Blocker(
                    "B20", str(member.folder / MANIFEST),
                    f"project '{project_id}' is placed at {path_text(one)} by {path_text(by_one)} "
                    f"and at {path_text(two)} by {path_text(by_two)}; which TCW 4 uses depends on the order it reads them",
                    f"add an entry for '{project_id}' to {MANIFEST} in {path_text(member.folder)} "
                    f"(or remove one of the two), then run 'tcw migrate' again")
            else:
                # The first entry decides, also one whose folder holds nothing.
                if answer.step != 0 or not entered:
                    continue
                folder = entered[0][1]
                same = [e for e in entered if _identity(e[1]) == _identity(folder)]
                match = self._clash(project_id, member, folder, {e[0] for e in same}, anchors)
                if match is None:
                    continue
                blocker = self._refused_choice(project_id, member, match, folder,
                                               min((e[2] for e in same), key=str))
            earlier = self._conflicts.get(key)
            if earlier in self.blockers and earlier != blocker:
                self.blockers.remove(earlier)
            self._conflicts[key] = blocker
            if len(places) < 2 and not self._stops(key):
                continue
            self.answers[key] = _Answer4(answer.folder, "conflict", answer.step)
            placed = self.placed.get(project_id)
            if placed is not None and placed.declared_by == member.id:
                self.placed[project_id] = replace(placed, how="conflict")

    def _could_consult(self, member: Member, project_id: str) -> list[Member]:
        """Every 4.0 project placed so far whose manifests a lookup asked
        from `member` could read before its search, in whatever order TCW 4
        reads the family: `member`'s ancestors and the projects below it,
        `project_id` itself left out, in the order TCW 4 consults them once
        it has read them all."""
        from tcw.store.project import family_order
        pool: dict[str, Member] = {pid: m for pid, m in self.read.items() if not m.three_x}
        folders = [(pid, p.folder) for pid, p in self.placed.items() if p.here]
        asked = _question(project_id, member)[1:]
        folders += [(pid, a.folder) for (pid, *asker), a in self.answers.items()
                    if tuple(asker) == asked and a.how not in ("absent", "conflict")]
        for pid, folder in folders:
            if pid in pool or pid == self.active.id:
                continue
            if pid not in self._peeked:
                self._peeked[pid] = read_member(pid, folder, "peeked")
            found = self._peeked[pid]
            if found is not None and not found.three_x:
                pool[pid] = found
        ids = [self.active.id, *pool]
        links = {pid: self._links_of(pid) for pid in ids}
        out: list[Member] = []
        seen = {_identity(member.folder)}
        for pid in family_order(member.id, links, ids):
            found = pool.get(pid)
            if pid == project_id or found is None or _identity(found.folder) in seen:
                continue
            seen.add(_identity(found.folder))
            out.append(found)
        return out

    def _entries(self, folder: Path, anchors: tuple[Path, Path] | None
                 ) -> dict[str, tuple[Path, Any]]:
        """The two manifests' entries as one, the personal one's first."""
        return _merged(self._layers(folder, anchors).entries)

    def _layers(self, folder: Path, anchors: tuple[Path, Path] | None) -> Layers4:
        """`manifest_layers_4`, each project's manifests read once a run."""
        key = Path(folder)
        if key not in self._manifests:
            self._manifests[key] = manifest_layers_4(key, anchors)
        return self._manifests[key]


def _question(project_id: str, member: Member) -> tuple[str, str, Any]:
    """Where `project_id` is, asked from `member`. Its folder counts too: what
    one copy of a project is told does not answer for another (TCW-264)."""
    return project_id, member.id, _identity(member.folder)


def _named_4(member: Member) -> tuple[list[str], list[str]]:
    """The IDs a 4.0 project's `parents:` and `children:` name."""
    from tcw.store.links import parse_children, parse_parents
    links = parse_parents(member.raw.get("parents"), ".")[0] or []
    children = parse_children(member.raw.get("children"), ".", own_id=member.id)[0]
    return [link.id for link in links], list(children)


def _entry_answer(folder: Path, step: int) -> _Answer4:
    """A deciding manifest entry's answer: its folder, whatever is there."""
    return _Answer4(folder, "manifest" if declares_project(folder, any_root_file=True) else "absent", step)


def _wrong_holder(folder: Path, project_id: str) -> str | None:
    """What is wrong with `folder` as the place of `project_id`, or None: it
    holds the project in either form, or nothing, which is "not on this
    machine". By TCW 4's own reading of the folder and in its words
    (`FsProjectRegistry._entry_answer`), except that a 3.x copy of the
    project is accepted, which that refuses."""
    probe = _probe_4(folder)
    if probe.kind in ("project", "legacy", "unversioned") and probe.id is not None:
        return None if probe.id == project_id else \
            f"which declares '{probe.id}', not '{project_id}'"
    if probe.kind == "version":
        return f"whose {SENTINEL} {probe.detail}"
    if probe.kind in ("unreadable", "unversioned"):
        return f"whose {SENTINEL} cannot be read: {probe.detail}"
    try:
        held = [p.name for p in Path(folder).iterdir()]
    except FileNotFoundError:
        return None
    except OSError as error:
        return (f"which cannot be listed, so whether it is empty is not known: "
                f"{error.strerror or error}")
    return f"which is not a TCW project: it holds files and no {SENTINEL}" \
        if set(held) - {".git"} else None


def _probe_4(folder: Path) -> Any:
    """What TCW 4 finds in `folder` (`FsProjectRegistry._probe`), with one
    kind more: `unversioned`, a `.tcw/tcw-config.yaml` with no version, which
    TCW 4 cannot read and this run reads as a 3.x one."""
    from tcw.store.project import FsProjectRegistry, _Probe
    path = Path(folder) / SENTINEL
    text = _text_of(path)
    if isinstance(text, str):
        probe = FsProjectRegistry._probe_text(text, path, legacy=False)
        if probe.kind != "version":
            return probe
        data = legacy.read_layer_3x(path, "shared").data
        return probe if VERSION_KEY in (data or {}) else replace(
            probe, kind="unversioned", detail="missing or invalid project id")
    if not isinstance(text, (FileNotFoundError, NotADirectoryError)):
        return _Probe("unreadable", detail=str(text), file=path)
    root = Path(folder) / legacy.ROOT_CONFIG
    text = _text_of(root)
    return FsProjectRegistry._probe_text(text, root, legacy=True) \
        if isinstance(text, str) else _Probe("none")


def _identity(folder: Path) -> Any:
    """`folder` as one place on disk, however it is spelled: its device and
    inode, or its resolved path where those cannot be read."""
    import os
    try:
        found = os.stat(folder)
    except OSError:
        return os.path.realpath(folder)
    return (found.st_dev, found.st_ino) if found.st_ino else os.path.realpath(folder)


def _holds_4(folder: Path, project_id: str) -> bool:
    """Whether `folder` holds `project_id` as a 4.0 project, which TCW 4 can
    read (a 3.x copy it cannot)."""
    if declared_id(folder) != project_id:
        return False
    held = read_member(project_id, Path(folder), "manifest")
    return held is not None and not held.three_x


def _occupied(folder: Path) -> bool:
    """Whether `folder` holds anything but a `.git` (TCW 4 reports an entry
    naming such a folder as a wrong folder, not as one not on this machine)."""
    try:
        return any(p.name != ".git" for p in Path(folder).iterdir())
    except OSError:
        return False


def declared_id(folder: Path) -> str | None:
    """The `id` the project at `folder` declares, in either form, or None
    when it holds no project or its file cannot be read."""
    for name in (legacy.ROOT_CONFIG, SENTINEL):
        path = Path(folder) / name
        if path.is_file():
            data = legacy.read_layer_3x(path, "shared").data
            value = data.get("id") if isinstance(data, dict) else None
            return value if isinstance(value, str) else None
    return None


def search_4(folder: Path, project_id: str,
             anchors: "tuple[Path, Path] | None | bool" = True) -> list[Path]:
    """4.0's search for `project_id` from the project at `folder` (TCW-107
    Design 2.4, 2.5): the folders next to it, then those enclosing it, that
    declare the ID, in either form, since a related project may not be
    migrated yet. Every match of the first round that has one is kept; the
    rounds, read from the main checkout inside a linked worktree, are the
    ones 4.0 searches (`search_rounds`).

    `anchors` is the linked worktree of the active project, the one 4.0
    runs from, as `worktree_anchors` gives it (None for none), or True when
    the project at `folder` is the active one, to probe `folder`: 4.0 reads
    every project's search through the active project's worktree."""
    from tcw.store.project import search_rounds, worktree_anchors
    folder = Path(folder)
    if anchors is True:
        anchors = worktree_anchors(folder)
    for holder, own, enclosing in search_rounds(folder, anchors):
        try:
            beside = sorted(p for p in holder.iterdir()
                            if p.is_dir() and p != own and p.name != ".tcw")
        except OSError:
            beside = []
        found = [c for c in (*beside, *enclosing) if declared_id(c) == project_id]
        if found:
            return found
    return []


@dataclass(frozen=True)
class Layers4:
    """The entries of a 4.0 project's two manifests, one mapping per
    manifest, the personal one first: each ID to the folder it names and the
    entry. Or no entries, and the `problem` with `file`, which makes TCW 4
    use neither manifest and fail a lookup that consults them (TCW-218).
    `refused` has the entries whose path cannot be expanded, with the file
    and the reason. Only a personal manifest may hold such a path, so each
    comes before any entry of the shared one (TCW-261)."""

    entries: list[dict[str, tuple[Path, Any]]]
    file: Path | None = None
    problem: str | None = None
    refused: dict[str, tuple[Path, str]] = field(default_factory=dict)


def manifest_layers_4(folder: Path, anchors: "tuple[Path, Path] | None") -> Layers4:
    """The manifests of the 4.0 project at `folder` as TCW 4 reads them
    (`FsProjectRegistry._manifests_of`): no personal one when this run skips
    personal files, and neither when one has a problem. The personal
    manifest is read where TCW 4 reads it (`personal_file`), and each
    entry's folder by TCW 4's rule (`entry_config_path`), both for a command
    run in the linked worktree `anchors`, the active project's (None for
    none) (TCW-166 Design 1)."""
    from tcw.project_files import (LOCAL_MANIFEST_NAME, MANIFEST, personal_files_skipped,
                                   root_of)
    from tcw.store.project import entry_config_path, manifest_entries, personal_file
    out: list[dict[str, tuple[Path, Any]]] = []
    refused: dict[str, tuple[Path, str]] = {}
    files = [] if personal_files_skipped() else [
        (personal_file(Path(folder), LOCAL_MANIFEST_NAME, anchors), True)]
    for path, personal in [*files, (Path(folder) / MANIFEST, False)]:
        entries, problems = manifest_entries(_text_of(path), path, personal=personal)
        if problems:
            return Layers4([], path, problems[0])
        if entries is None:
            continue
        layer: dict[str, tuple[Path, Any]] = {}
        for project_id, entry in entries.items():
            try:
                written = str(Path(entry.path).expanduser())
            except RuntimeError as error:       # `~name` naming no user
                refused[project_id] = (path, f"entry for '{project_id}': {error}")
                continue
            target = root_of(entry_config_path(Path(folder) / SENTINEL, written,
                                               entry.url, anchors))
            layer[project_id] = (target, entry)
        out.append(layer)
    return Layers4(out, refused=refused)


def _text_of(path: Path) -> "str | Exception":
    """The text of the file at `path`, or the error that reading it gave."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return error


def personal_entries(folder: Path, anchors: "tuple[Path, Path] | None"
                     ) -> tuple[set[str], tuple[Path, str] | None]:
    """The IDs the personal manifest of the project at `folder` already has
    an entry for, whether or not this run uses personal files: for a run
    about to write one there. With it, the file and its first problem, when
    it has one, so that nothing can be added to it."""
    from tcw.project_files import LOCAL_MANIFEST_NAME
    from tcw.store.project import manifest_entries, personal_file
    path = personal_file(Path(folder), LOCAL_MANIFEST_NAME, anchors)
    entries, problems = manifest_entries(_text_of(path), path, personal=True)
    return set(entries or {}), (path, problems[0]) if problems else None


def _merged(layers: list[dict[str, tuple[Path, Any]]]) -> dict[str, tuple[Path, Any]]:
    """The manifests' entries as one, the first manifest's entry kept for an
    ID both name."""
    out: dict[str, tuple[Path, Any]] = {}
    for layer in layers:
        for project_id, value in layer.items():
            out.setdefault(project_id, value)
    return out


def read_family(root: Path, project_id: str, mapping: dict[str, Any]) -> Family:
    """The active project at `root`, with `mapping` its shared configuration
    in either form, and every project its own `projects:` entries name,
    placed where 3.x placed it and not yet read."""
    active = Member(project_id, Path(root), "3.x", mapping, "active")
    family = Family(active)
    for relation in active.relations():
        folder, how = legacy.locate_3x(root, relation)
        family.placed.setdefault(relation.id,
                                 Placed(relation.id, folder, how, relation, project_id))
    return family
