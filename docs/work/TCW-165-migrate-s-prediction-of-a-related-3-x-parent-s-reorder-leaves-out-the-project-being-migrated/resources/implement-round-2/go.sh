#!/bin/bash
# TCW-165 implement round 2, criterion 10: the source as committed (newtree)
# against main (maintree), at most three processes at once.
S=/private/tmp/claude-501/s/918814557299/scratchpad/impl165
PY=/private/tmp/claude-501/s/809868401595/scratchpad/wt/TCW-165/.venv/bin/python
cd $S
export WORKDIR=$S/work
log() { echo "$(date +%T) $*" >> $S/go.log; }
run() {
  case $1 in
    build400) $PY build.py families-400.json 1000 $S/fam400 $S/maintree ;;
    buildg3) $PY build.py families-g3.json 20000 $S/famg3 $S/maintree ;;
    builds4) $PY build.py families-s4.json 30000 $S/fams4 $S/maintree ;;
    dry400) $PY dry.py $S/fam400 families-400.json d400 ;;
    dryg3) $PY dry.py $S/famg3 families-g3.json dg3 ;;
    drys4) $PY dry.py $S/fams4 families-s4.json ds4 ;;
    new) $PY e2e2.py $S/newtree $S/all-cases-$2.json $S/all-new-$2.json ;;
    main) $PY e2e2.py $S/maintree $S/all-cases-$2.json $S/all-main-$2.json ;;
  esac
}
batch() {
  for job in "$@"; do
    job=${job/:/ }
    while [ $(jobs -rp | wc -l) -ge 3 ]; do sleep 5; done
    log "start $job"
    ( run $job >> $S/go.log 2>&1; log "end $job" ) &
  done
  wait
}
batch build400 buildg3 builds4
$PY cases.py $S/fam400 families-400.json 4 >> $S/go.log 2>&1
batch dry400 dryg3 drys4 new:0 new:1 new:2 new:3 main:0 main:1 main:2 main:3
$PY withheld.py >> $S/go.log 2>&1
$PY trees.py >> $S/go.log 2>&1
log DONE
