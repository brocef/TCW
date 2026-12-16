#!/bin/bash
# Runs the 2,522 pairs for each variant, at most 3 processes at once.
R=/private/tmp/claude-501/s/918814557299/scratchpad/r3
PY=/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165/.venv/bin/python
W=/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165
cd $R
run() { # variant shard
  case $1 in
    E) TRIALSTAT=$R/trial-E-$2.jsonl $PY e2e.py $W all-cases-$2.json all-E-$2.json $R/patchE.py ;;
    C) ANC=own FIX5=1 E3D=1 $PY e2e.py $W all-cases-$2.json all-C-$2.json $R/patchE.py ;;
    main) $PY e2e.py $R/maintree all-cases-$2.json all-main-$2.json ;;
  esac
}
# JOBS: variant:shard pairs; by default the ones run for the spec's first table.
for job in ${JOBS:-E:0 E:1 E:2 E:3 main:0 main:1 main:2 main:3}; do
  job=${job/:/ }
  while [ $(jobs -rp | wc -l) -ge 3 ]; do sleep 5; done
  run $job >> runall.log 2>&1 &
done
wait
echo DONE >> runall.log
