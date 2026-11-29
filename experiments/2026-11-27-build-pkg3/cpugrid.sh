#!/bin/bash
# CPU check of the package-3 build (docs/build-pkg3-2026-11-27.md): the 48-pair identity grid played with the upload-shaped
# folders of mkup.py at --tle 10 (the server's limit; cpu.soft_us at its upload value 5000), off (BASE26 + MARK) and pkg3
# (PKG3 + MARK) side by side, and pkg3log (PKG3 + MARK + LOG: debug.report, for the caught exceptions). Replays outside the repo.
#   S=<scratch pkg3/> bash cpugrid.sh
set -u
cd "$(dirname "$0")/../.."
E=experiments/2026-11-27-build-pkg3
R=experiments/2026-11-25-v15-step45/rungames15.py
IDOPP=bots/v4d/main.py,bots/_probe/spike_raider.py,bots/_probe/early_sentinel.py,bots/_probe/siege_drain.py
IDMAPS=senja,fano,dovre,hallands,tjorn,heimaey
for N in off pkg3 pkg3log; do
  export RG_KEEP=$S/replays_cpu_$N RG_BOTS=$S/
  mkdir -p $RG_KEEP
  rm -f $E/rows_cpu_$N.jsonl
  { echo "\$ RG_KEEP=\$S/replays_cpu_$N python3 -I $R $E/rows_cpu_$N.jsonl --grid \$S/up/$N $IDOPP $IDMAPS 1 --swap --tle 10"
    python3 -I $R $E/rows_cpu_$N.jsonl --grid $S/up/$N $IDOPP $IDMAPS 1 --swap --tle 10 || echo "EXIT $?"
  } > $E/run_cpu_$N.log 2>&1
done
echo CPUDONE > $S/cpu.done
