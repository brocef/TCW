"""A skill does not repeat the wording of a guide, the README or another skill
(TCW-201, from TCW-197's Design 5.2).

Each kind of documentation fact has one owner, written down in
`docs/development/documentation.md`, "Who owns each kind of fact"; every other
document links to it. This test catches the commonest way that breaks: a
paragraph copied, or nearly copied, from one document into another. It sees
close wording only. A copy reworded enough to share few runs of five words is
for review to catch, by the rules.

How it measures:

- **Files:** every `*.md` under `skills/` (at any depth), every `*.md` in
  `docs/guide/`, and `README.md`.
- **Paragraphs:** text separated by blank lines; each list item is a paragraph
  of its own; fenced code blocks, table rows, headings and a leading YAML
  front-matter block are left out; a paragraph of fewer than `MIN_WORDS` words
  is left out.
- **Words:** lowercase; a Markdown link counts as its link text; the words are
  the runs of letters, digits and underscores.
- **Score:** each paragraph becomes the set of its runs of `RUN` consecutive
  words; two paragraphs score the number of runs they share divided by the
  number in the smaller set, so a short paragraph copied whole into a longer
  one still scores 1.
- **Pairs:** a skill paragraph against a guide paragraph, a README paragraph,
  or a paragraph in another skill file. Never two paragraphs of one file, and
  never two that are both from guides or the README.
- A pair scoring `THRESHOLD` or more is reported, unless `ALLOWED` lists it.

`ALLOWED` names each known copy by a phrase from each side, not by line, so an
entry survives lines moving, and gives its reason. An entry whose phrase
matches no paragraph, or more than one, fails; so does one whose paragraphs are
no longer a close copy, so the list cannot go stale.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

THRESHOLD = 0.8
RUN = 5
MIN_WORDS = 20

RULES = "docs/development/documentation.md#who-owns-each-kind-of-fact"

LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+")
WORD = re.compile(r"[a-z0-9_]+")
SKILL_FILE = re.compile(r"^skills/[^/]+/SKILL\.md$")
FENCES = ("```", "~~~")


@dataclass(frozen=True)
class Paragraph:
    path: str
    line: int
    words: tuple[str, ...]

    @property
    def text(self) -> str:
        return " ".join(self.words)

    def contains(self, phrase: str) -> bool:
        return f" {phrase} " in f" {self.text} "

    def __str__(self) -> str:
        start = " ".join(self.words[:10])
        return f"{self.path}:{self.line} ({start} …)"


@dataclass(frozen=True)
class Pair:
    a: Paragraph
    b: Paragraph
    score: float


@dataclass(frozen=True)
class Allowed:
    file_a: str
    phrase_a: str
    file_b: str
    phrase_b: str
    reason: str

    def __str__(self) -> str:
        return f"{self.file_a} {self.phrase_a!r} ~ {self.file_b} {self.phrase_b!r}"


NOT_YET_SWEPT = "not yet swept: removed when its section is next edited"

# The known close copies, each with its reason (TCW-201 spec, Design 3).
# Phrases are written as the test reads them: lowercase words, single spaces.
ALLOWED: tuple[Allowed, ...] = (
    Allowed("skills/configure/references/work.md",
            "a hook is a command binding in a pre or post list",
            "docs/guide/configuration.md",
            "a hook is a command binding in a pre or post list",
            NOT_YET_SWEPT),
    Allowed("skills/capabilities/SKILL.md",
            "can also be created and edited through the local tcw serve web app",
            "skills/taxonomy/SKILL.md",
            "can also be created and edited through the local tcw serve web app",
            NOT_YET_SWEPT),
    Allowed("skills/configure/references/projects.md",
            "tcw manifest local yaml personal to this machine and never",
            "docs/guide/multi-repo.md",
            "tcw manifest local yaml personal to this machine and never",
            NOT_YET_SWEPT),
    Allowed("skills/configure/references/stores.md",
            "state file tcw taxonomy yaml or tcw capability yaml beside the record s description md",
            "docs/guide/taxonomy-and-capabilities.md",
            "state file tcw taxonomy yaml or tcw capability yaml beside the record s description md",
            NOT_YET_SWEPT),
)

# Every skill's "Version check" paragraph is the same on purpose: each skill
# must stand alone in every harness (`.tcw/prompts/lifecycle/harness.md`).
# Any two such paragraphs, in two `skills/*/SKILL.md` files, are allowed.
VERSION_CHECK = "version check"


def paragraphs(path: str, text: str) -> list[Paragraph]:
    """Every paragraph of one document, of any length, as the test splits it."""
    lines = text.splitlines()
    skip = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                skip = i + 1
                break
    out: list[Paragraph] = []
    cur: list[str] = []
    start = 0
    fence = None

    def flush() -> None:
        if cur:
            words = WORD.findall(LINK.sub(r"\1", " ".join(cur)).lower())
            out.append(Paragraph(path, start, tuple(words)))
            cur.clear()

    for n, line in enumerate(lines, 1):
        if n <= skip:
            continue
        stripped = line.lstrip()
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue
        opening = next((f for f in FENCES if stripped.startswith(f)), None)
        if opening:
            flush()
            fence = opening
            continue
        if stripped.startswith("|") or stripped.startswith("#"):
            flush()
            continue
        if not line.strip():
            flush()
            continue
        if LIST_ITEM.match(line):
            flush()
            line = LIST_ITEM.sub("", line, count=1)
        if not cur:
            start = n
        cur.append(line)
    flush()
    return out


def _runs(p: Paragraph) -> frozenset[tuple[str, ...]]:
    w = p.words
    return frozenset(w[i:i + RUN] for i in range(len(w) - RUN + 1))


def _kind(path: str) -> str:
    return "skill" if path.startswith("skills/") else "guide"


def near_copies(texts: dict[str, str]) -> list[Pair]:
    """Every pair of paragraphs in `texts` ({path: text}) scoring `THRESHOLD`
    or more, by the rules in the module docstring."""
    units = [(p, _runs(p)) for path, text in sorted(texts.items())
             for p in paragraphs(path, text) if len(p.words) >= MIN_WORDS]
    index: dict[tuple[str, ...], list[int]] = defaultdict(list)
    for i, (_, runs) in enumerate(units):
        for run in runs:
            index[run].append(i)
    shared: dict[tuple[int, int], int] = defaultdict(int)
    for ids in index.values():
        for a, b in combinations(ids, 2):
            shared[(a, b)] += 1
    pairs = []
    for (a, b), n in shared.items():
        (pa, ra), (pb, rb) = units[a], units[b]
        if pa.path == pb.path:
            continue
        if _kind(pa.path) == "guide" and _kind(pb.path) == "guide":
            continue
        score = n / min(len(ra), len(rb))
        if score >= THRESHOLD:
            pairs.append(Pair(pa, pb, score))
    return sorted(pairs, key=lambda p: (-p.score, p.a.path, p.a.line, p.b.path, p.b.line))


def _matches(texts: dict[str, str], path: str, phrase: str) -> list[Paragraph]:
    return [p for p in paragraphs(path, texts.get(path, "")) if p.contains(phrase)]


def _is_version_check(p: Paragraph) -> bool:
    return bool(SKILL_FILE.match(p.path)) and p.text.startswith(VERSION_CHECK)


def phrase_problems(texts: dict[str, str], allowed=ALLOWED) -> list[str]:
    """Each allowed entry whose phrase does not match exactly one paragraph in
    its file."""
    problems = []
    for entry in allowed:
        for path, phrase in ((entry.file_a, entry.phrase_a), (entry.file_b, entry.phrase_b)):
            found = _matches(texts, path, phrase)
            if len(found) != 1:
                problems.append(f"{entry}: {phrase!r} matches {len(found)} paragraphs "
                                f"of {path}, not 1")
    return problems


def _entry_paragraphs(texts, entry) -> tuple[Paragraph, Paragraph] | None:
    a = _matches(texts, entry.file_a, entry.phrase_a)
    b = _matches(texts, entry.file_b, entry.phrase_b)
    return (a[0], b[0]) if len(a) == 1 and len(b) == 1 else None


def is_allowed(pair: Pair, texts: dict[str, str], allowed=ALLOWED) -> bool:
    if _is_version_check(pair.a) and _is_version_check(pair.b):
        return True
    for entry in allowed:
        found = _entry_paragraphs(texts, entry)
        if found and {pair.a, pair.b} == set(found):
            return True
    return False


def stale_entries(texts: dict[str, str], pairs: list[Pair], allowed=ALLOWED) -> list[str]:
    """Each allowed entry whose two paragraphs are no longer a reported pair.
    An entry whose phrases do not match is `phrase_problems`'s to report."""
    reported = {frozenset((p.a, p.b)) for p in pairs}
    stale = []
    for entry in allowed:
        found = _entry_paragraphs(texts, entry)
        if found and frozenset(found) not in reported:
            stale.append(f"{entry}: no longer a close copy; delete this entry")
    return stale


def version_check_skills(texts: dict[str, str]) -> set[str]:
    """The `skills/*/SKILL.md` files that have a "Version check" paragraph.
    The rule allowing them is stale when fewer than two do."""
    return {p.path for path, text in texts.items()
            for p in paragraphs(path, text) if _is_version_check(p)}


def documents() -> dict[str, str]:
    """The real files the test reads, by path from the repository root."""
    paths = sorted((REPO / "skills").rglob("*.md"))
    paths += sorted((REPO / "docs/guide").glob("*.md"))
    paths.append(REPO / "README.md")
    return {p.relative_to(REPO).as_posix(): p.read_text(encoding="utf-8") for p in paths}


# ── over the real files ───────────────────────────────────────────────────────


def test_no_skill_repeats_another_document():
    texts = documents()
    bad = [p for p in near_copies(texts) if not is_allowed(p, texts)]
    assert not bad, (
        "a skill repeats most of the wording of another document. Write the fact "
        f"once, in the document that owns it ({RULES}), and link to it from the "
        "other; or, for a deliberate copy, add an entry to ALLOWED in "
        "tests/test_one_owner_per_fact.py with its reason:\n  "
        + "\n  ".join(f"{p.a}  ~  {p.b}  score {p.score:.2f}" for p in bad))


def test_the_rules_link_in_the_failure_message_resolves():
    from tests.test_docs_describe_3_0 import anchors
    path, _, heading = RULES.partition("#")
    assert heading in anchors((REPO / path).read_text(encoding="utf-8"))


def test_every_allowed_phrase_matches_one_paragraph():
    problems = phrase_problems(documents())
    assert not problems, "\n".join(problems)


def test_every_allowed_pair_is_still_a_close_copy():
    texts = documents()
    stale = stale_entries(texts, near_copies(texts))
    assert not stale, "\n".join(stale)
    skills = version_check_skills(texts)
    assert len(skills) >= 2, (
        f"only {sorted(skills)} have a {VERSION_CHECK!r} paragraph; the rule allowing "
        "copies of it is stale: delete VERSION_CHECK and its use")


# ── on made-up text ───────────────────────────────────────────────────────────


def _words(prefix: str, n: int) -> str:
    return " ".join(f"{prefix}{i}" for i in range(n))


PARA = _words("w", 40)


def _paths(pairs: list[Pair]) -> set[frozenset[str]]:
    return {frozenset((p.a.path, p.b.path)) for p in pairs}


def test_a_skill_paragraph_copied_from_a_guide_is_reported():
    pairs = near_copies({"skills/a/SKILL.md": PARA, "docs/guide/a.md": PARA})
    assert _paths(pairs) == {frozenset(("skills/a/SKILL.md", "docs/guide/a.md"))}
    assert pairs[0].score == 1.0


def test_a_skill_paragraph_copied_from_another_skill_is_reported():
    pairs = near_copies({"skills/a/SKILL.md": PARA, "skills/b/SKILL.md": PARA})
    assert _paths(pairs) == {frozenset(("skills/a/SKILL.md", "skills/b/SKILL.md"))}


def test_a_guide_paragraph_wrapped_inside_a_longer_skill_paragraph_is_reported():
    guide = _words("g", 30)
    skill = f"{_words('before', 30)} {guide} {_words('after', 30)}"
    pairs = near_copies({"skills/a/SKILL.md": skill, "docs/guide/a.md": guide})
    assert _paths(pairs) == {frozenset(("skills/a/SKILL.md", "docs/guide/a.md"))}
    assert pairs[0].score == 1.0


def test_two_paragraphs_inside_one_skill_file_are_not_compared():
    assert near_copies({"skills/a/SKILL.md": f"{PARA}\n\n{PARA}\n"}) == []


def test_a_guide_and_the_readme_are_not_compared():
    assert near_copies({"docs/guide/a.md": PARA, "README.md": PARA}) == []


def test_a_paragraph_of_fewer_than_twenty_words_is_not_compared():
    short = _words("w", 19)
    assert near_copies({"skills/a/SKILL.md": short, "docs/guide/a.md": short}) == []


def test_list_items_fences_tables_and_headings_are_split_or_left_out():
    text = ("---\nname: x\n---\n\n# " + PARA + "\n\n| " + PARA + " |\n\n```\n" + PARA
            + "\n```\n\n~~~\n" + PARA + "\n~~~\n\n- " + _words("a", 25) + "\n- "
            + _words("b", 25) + "\n  " + _words("c", 5) + "\n")
    found = paragraphs("skills/a/SKILL.md", text)
    assert [(p.line, len(p.words)) for p in found] == [(17, 25), (18, 30)]


def test_a_link_counts_as_its_text():
    found = paragraphs("x.md", "See [the Guide](../guide/x.md#a-b) now.")
    assert found[0].text == "see the guide now"


ENTRY = Allowed("skills/a/SKILL.md", "w1 w2 w3", "docs/guide/a.md", "w1 w2 w3", "a reason")


def test_an_allowed_pair_is_not_reported_as_a_problem():
    texts = {"skills/a/SKILL.md": PARA, "docs/guide/a.md": PARA}
    pairs = near_copies(texts)
    assert pairs and all(is_allowed(p, texts, (ENTRY,)) for p in pairs)
    assert phrase_problems(texts, (ENTRY,)) == []


def test_an_allowed_entry_reworded_below_the_threshold_is_stale():
    reworded = " ".join(w if i % 4 else "other" for i, w in enumerate(PARA.split()))
    texts = {"skills/a/SKILL.md": reworded, "docs/guide/a.md": PARA}
    pairs = near_copies(texts)
    assert pairs == []
    stale = stale_entries(texts, pairs, (ENTRY,))
    assert stale == [f"{ENTRY}: no longer a close copy; delete this entry"]
    assert phrase_problems(texts, (ENTRY,)) == []


def test_an_allowed_entry_whose_phrase_matches_nothing_is_reported():
    texts = {"skills/a/SKILL.md": PARA, "docs/guide/a.md": _words("z", 40)}
    assert phrase_problems(texts, (ENTRY,)) == [
        f"{ENTRY}: 'w1 w2 w3' matches 0 paragraphs of docs/guide/a.md, not 1"]


def test_an_allowed_entry_whose_phrase_matches_two_paragraphs_is_reported():
    texts = {"skills/a/SKILL.md": PARA, "docs/guide/a.md": f"{PARA}\n\n{PARA}\n"}
    assert phrase_problems(texts, (ENTRY,)) == [
        f"{ENTRY}: 'w1 w2 w3' matches 2 paragraphs of docs/guide/a.md, not 1"]


def test_the_version_check_rule_allows_any_two_skills():
    para = "**Version check** " + _words("v", 30)
    texts = {"skills/a/SKILL.md": para, "skills/b/SKILL.md": para}
    pairs = near_copies(texts)
    assert pairs and all(is_allowed(p, texts, ()) for p in pairs)
    assert version_check_skills(texts) == {"skills/a/SKILL.md", "skills/b/SKILL.md"}


def test_the_version_check_rule_covers_only_skill_files():
    para = "**Version check** " + _words("v", 30)
    texts = {"skills/a/SKILL.md": para, "skills/b/references/x.md": para}
    pairs = near_copies(texts)
    assert pairs and not any(is_allowed(p, texts, ()) for p in pairs)
    assert version_check_skills(texts) == {"skills/a/SKILL.md"}
