#!/bin/bash
# The chosen design (patchE.py with FIX5=1 and E3D=1): 2,522 pairs, then the three dry-run sets, then the withholding pairs of the other two sets.
R=/private/tmp/claude-501/s/918814557299/scratchpad/r3
PY=/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165/.venv/bin/python
cd $R
JOBS="C:0 C:1 C:2 C:3" ./runall.sh
$PY dry.py $R/fam400 families-400.json d400 > d400.log 2>&1
$PY dry.py $R/famg3 families-g3.json dg3 > dg3.log 2>&1
$PY dry.py $R/fams4 families-s4.json ds4 > ds4.log 2>&1
$PY withheld.py > withheld.log 2>&1
echo DONE > both.done
