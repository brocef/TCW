"""Measure a shingle-Jaccard near-copy check for TCW-197 (throwaway).

Paragraphs: split on blank lines; each list item is its own paragraph; fenced
code blocks and table rows are dropped; headings dropped.
Normalization: lowercase; markdown links reduced to their text; backticks,
emphasis and other punctuation removed; whitespace collapsed.
Shingles: runs of K consecutive words. Score: |A & B| / |A | B|.
Pairs: skill vs guide, skill vs README, skill vs skill (different files).
"""
import re
import sys
import time
from collections import defaultdict
from itertools import combinations
from pathlib import Path

REPO = Path(sys.argv[1])
K = int(sys.argv[2]) if len(sys.argv) > 2 else 5
MIN_WORDS = int(sys.argv[3]) if len(sys.argv) > 3 else 20
SHOW = float(sys.argv[4]) if len(sys.argv) > 4 else 0.3
MODE = sys.argv[5] if len(sys.argv) > 5 else "jaccard"

LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+")
WORD = re.compile(r"[a-z0-9_]+")


def paragraphs(text):
    out, cur, start, fence = [], [], None, False
    lines = text.splitlines()
    skip = 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                skip = i + 1
                break
    for n, line in enumerate(lines, 1):
        if n <= skip:
            continue
        if line.strip().startswith("```"):
            fence = not fence
            if cur:
                out.append((start, " ".join(cur))); cur = []
            continue
        if fence or line.lstrip().startswith("|") or line.lstrip().startswith("#"):
            if cur:
                out.append((start, " ".join(cur))); cur = []
            continue
        if not line.strip() or LIST_ITEM.match(line):
            if cur:
                out.append((start, " ".join(cur))); cur = []
            if not line.strip():
                continue
        if not cur:
            start = n
        cur.append(LIST_ITEM.sub("", line, count=1) if not cur else line)
    if cur:
        out.append((start, " ".join(cur)))
    return out


def shingles(par):
    words = WORD.findall(LINK.sub(r"\1", par).lower())
    if len(words) < MIN_WORDS:
        return None
    return frozenset(tuple(words[i:i + K]) for i in range(len(words) - K + 1))


def main():
    t0 = time.perf_counter()
    skills = sorted(REPO.glob("skills/**/*.md"))
    guides = sorted(REPO.glob("docs/guide/*.md")) + [REPO / "README.md"]
    units = []  # (kind, rel, line, shingle set)
    for kind, files in (("skill", skills), ("guide", guides)):
        for f in files:
            rel = f.relative_to(REPO).as_posix()
            for line, par in paragraphs(f.read_text(encoding="utf-8")):
                sh = shingles(par)
                if sh:
                    units.append((kind, rel, line, sh))
    index = defaultdict(list)
    for i, u in enumerate(units):
        for s in u[3]:
            index[s].append(i)
    shared = defaultdict(int)
    for ids in index.values():
        if len(ids) > 50:
            continue
        for a, b in combinations(ids, 2):
            shared[(a, b)] += 1
    hits = []
    for (a, b), n in shared.items():
        ua, ub = units[a], units[b]
        if ua[1] == ub[1]:
            continue
        if ua[0] == "guide" and ub[0] == "guide":
            continue
        jac = n / len(ua[3] | ub[3])
        con = n / min(len(ua[3]), len(ub[3]))
        score = con if MODE == "containment" else jac
        if score >= SHOW:
            hits.append((score, jac, con, f"{ua[1]}:{ua[2]}", f"{ub[1]}:{ub[2]}"))
    elapsed = time.perf_counter() - t0
    for score, jac, con, a, b in sorted(hits, reverse=True):
        print(f"jac={jac:.3f} con={con:.3f}  {a}  ~  {b}")
    print(f"units={len(units)} pairs_scored={len(shared)} k={K} min_words={MIN_WORDS} "
          f"elapsed={elapsed:.2f}s", file=sys.stderr)


main()
