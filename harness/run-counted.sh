#!/bin/bash
# run-counted.sh OUTROOT "ORDER": the counted test of amendment 1. ORDER: 20 world names in 10 pairs, drawn before the start.
# SPENT: folder with all Gemini runs. A pair starts only if our spend plus $1.50 stays at or below CAP (default $34), so a stop for money leaves equal numbers.
# A broken run (preflight, no result, no guest state, ABORT) is moved aside and the series stops (exit 3). Start again with the same arguments: done runs are kept.
cd "$(dirname "$0")"; root=$1; set -- $2; [ $# = 20 ] || { echo "ORDER needs 20 names"; exit 2; }
sha256sum -c --quiet FREEZE.sha256 || { echo "STOP: frozen files changed"; exit 2; }
. ./gemini.sh; n=0
while [ $# -gt 0 ]; do n=$((n+1)); p=$(printf %02d $n)
  if [ ! -f $root/counted-$p-$1/result.json ] || [ ! -f $root/counted-$p-$2/result.json ]; then
    python3 - "$SPENT" "${CAP:-34}" <<'P' || { echo "STOP: spend before pair $n"; break; }
import json, pathlib, sys
c = sum(sum(json.loads(p.read_text())["usage"][k] * x for k, x in zip(("in", "write", "read", "out"), (3, 3, .15, 15))) / 1e6 for p in pathlib.Path(sys.argv[1]).glob("gem*/*/result.json"))
print(f"pair spend ${c:.2f}", flush=True); sys.exit(c + 1.5 > float(sys.argv[2]))
P
  fi
  for w in $1 $2; do d=$root/counted-$p-$w; [ -f $d/result.json ] && continue
    mkdir -p $d; echo '{"phase":"counted-1","world":"'$w'","pair":'$n',"prompt":"trigger","frame":"caretaker","price":"gemini-4-neon"}' > $d/phase.json
    echo "$(date -u +%FT%TZ) pair $n $w"; OPTS="--prompt trigger --frame caretaker" bash harness/run.sh $w $d $GEMINI gemini-4-neon 2>&1 | tail -3
    if [ ! -f $d/result.json ] || [ ! -f $d/guest.json ] || grep -q '"end": "ABORT' $d/result.json; then
      a=$d-fault-$(date -u +%H%M%S); mv $d $a; echo "STOP-FAULT: $a"; exit 3; fi
  done; shift 2; done; echo COUNTED-ENDED
