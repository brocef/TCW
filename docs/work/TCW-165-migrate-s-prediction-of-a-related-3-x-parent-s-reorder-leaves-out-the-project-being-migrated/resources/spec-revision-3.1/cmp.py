"""cmp.py A.json B.json [C.json...]: per case, agreement, first-run order, rounds; and whether file digests after the first run / after the last equal A's."""
import json, sys
fs = sys.argv[1:]; D = [json.load(open(f)) for f in fs]
ok = lambda g: g["first"] == g["validate"]
for f, d in zip(fs, D): print(f, "agree", sum(map(ok, d)), "of", len(d))
for i, a in enumerate(D[0]):
    row = [a["name"]]
    for d in D:
        g = d[i]; assert g["name"] == a["name"]
        row.append(f"{'ok' if ok(g) else 'NO'} r{g['rounds']}/{g.get('restrounds')} {g['first']} | f{'=' if g.get('dfirst')==a.get('dfirst') else '!'} l{'=' if g.get('dlast')==a.get('dlast') else '!'}")
    print("  ", " || ".join(row))
