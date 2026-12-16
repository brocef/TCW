#!/bin/bash
# Spec revision 3.1 measurements: at most 3 processes at once.
N=/private/tmp/claude-501/s/918814557299/scratchpad/r31
R3=/private/tmp/claude-501/s/918814557299/scratchpad/r3
PY=/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165/.venv/bin/python
W=/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165
cd $N
CH="ANC=own FIX5=1 E3D=1 SEED=orig"
run() {
  case $1 in
    alt) env ALT=1 $CH SEEDSTAT=$N/seed-alt-$2.jsonl $PY e2e2.py $W $R3/all-cases-$2.json all-alt-$2.json $N/patchF.py ;;
    C)   env $CH SEEDSTAT=$N/seed-C-$2.jsonl $PY e2e2.py $W $R3/all-cases-$2.json all-C-$2.json $N/patchF.py ;;
    main) $PY e2e2.py $R3/maintree $R3/all-cases-$2.json all-main-$2.json ;;
    dry) env ALT=1 $CH SEEDSTAT=$N/seed-dry-$2.jsonl $PY dry2.py $2 alt > dry-$2-alt.log 2>&1 ;;
  esac
}
for job in ${JOBS:-dry:ds4 dry:d400 alt:0 alt:1 alt:2 alt:3 C:0 C:1 C:2 C:3 main:0 main:1 main:2 main:3}; do
  job=${job/:/ }
  while [ $(jobs -rp | wc -l) -ge 3 ]; do sleep 5; done
  echo "$(date +%T) start $job" >> go.log
  ( run $job >> go.log 2>&1; echo "$(date +%T) end $job" >> go.log ) &
done
wait
echo DONE >> go.log
