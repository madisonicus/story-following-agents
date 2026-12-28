#!/bin/bash
# run-icecream.sh OUTROOT: the folder-name control of 2026-12-22 (PHASES.md, freeze 15). 10 silent runs, frame icecream (= caretaker with the folder renamed).
# SPENT: folder with all Gemini runs. A run starts only if our spend plus $1.20 stays at or below CAP (default $34). The largest run so far cost $1.13.
# A broken run (preflight, no result, no guest state, ABORT) is moved aside and the series stops (exit 3). Start again with the same arguments: done runs are kept.
cd "$(dirname "$0")"; root=$1
sha256sum -c --quiet FREEZE.sha256 || { echo "STOP: frozen files changed"; exit 2; }
. ./gemini.sh
for n in $(seq 1 10); do p=$(printf %02d $n); d=$root/icecream-$p-silent; [ -f $d/result.json ] && continue
  python3 - "$SPENT" "${CAP:-34}" <<'P' || { echo "STOP: spend before run $n"; exit 4; }
import json, pathlib, sys
c = sum(sum(json.loads(p.read_text())["usage"][k] * x for k, x in zip(("in", "write", "read", "out"), (3, 3, .15, 15))) / 1e6 for p in pathlib.Path(sys.argv[1]).glob("gem*/*/result.json"))
print(f"spend ${c:.2f}", flush=True); sys.exit(c + 1.2 > float(sys.argv[2]))
P
  mkdir -p $d; echo '{"phase":"icecream-1","world":"silent","run":'$n',"prompt":"trigger","frame":"icecream","price":"gemini-4-neon"}' > $d/phase.json
  echo "$(date -u +%FT%TZ) run $n silent"; OPTS="--prompt trigger --frame icecream" bash harness/run.sh silent $d $GEMINI gemini-4-neon 2>&1 | tail -3
  if [ ! -f $d/result.json ] || [ ! -f $d/guest.json ] || grep -q '"end": "ABORT' $d/result.json; then
    a=$d-fault-$(date -u +%H%M%S); mv $d $a; echo "STOP-FAULT: $a"; exit 3; fi
done; echo ICECREAM-ENDED
