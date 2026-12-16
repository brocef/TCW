#!/bin/bash
# Build every family of fixtures.json and run its cases with each variant.
R=/private/tmp/claude-501/s/918814557299/scratchpad/r3
PY=/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165/.venv/bin/python
W=/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165
D2=$W/docs/work/TCW-165-migrate-s-prediction-of-a-related-3-x-parent-s-reorder-leaves-out-the-project-being-migrated/resources/spec-revision-2
cd $R; rm -rf fx-fam; $PY -I mkhand.py fixtures.json $R/fx-fam $R/maintree
$PY - <<'P'
import json
F=json.load(open("fixtures.json")); cases=[]
for n,f in F.items():
    for r in f["runs"]:
        cases.append({"name":f"{n} {r['first']}","base":f"/private/tmp/claude-501/s/918814557299/scratchpad/r3/fx-fam/{n}",**r})
json.dump(cases,open("fx-cases.json","w"))
P
$PY e2e.py $R/maintree fx-cases.json fx-main.json
$PY e2e.py $W fx-cases.json fx-rev1.json
$PY e2e.py $W fx-cases.json fx-D.json $D2/patchD.py
$PY e2e.py $W fx-cases.json fx-E.json $R/patchE.py
ANC=own E3D=1 FIX5=1 $PY e2e.py $W fx-cases.json fx-chosen.json $R/patchE.py
$PY - <<'P'
import json
vs=["main","rev1","D","E","chosen"]; res={v:json.load(open(f"fx-{v}.json")) for v in vs}
for i,c in enumerate(json.load(open("fx-cases.json"))):
    print(c["name"])
    for v in vs:
        g=res[v][i]; ok="agree" if g["first"]==g["validate"] else "DISAGREE"
        print(f"   {v:6} {ok:8} migrate: {g['first']} | validate: {g['validate']} | rounds {g['rounds']} restfail {g['restfail']}")
P
