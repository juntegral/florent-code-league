#!/bin/bash
# Which of the X entry's switch paths ran (exercise check of the identity entry X, not an identity test): v15 X + REPORT
# (scratch bots_strike/v15/id_Xr.py) vs 4 opponents on fano and senja, seat A, seed 1, --tle 0, one game at a time; the
# stats keys of the last V3 report line of every unit, summed over the team.   S=<scratch> xr_stats.sh
cd "$(dirname "$0")/../.."
for m in fano senja; do for o in bots/v4d/main.py bots/_probe/spike_raider.py bots/_probe/siege_drain.py bots/_probe/early_sentinel.py; do
  .venv/bin/fcode run ${S:?}/bots_strike/v15/id_Xr.py $o maps/$m.map26 --seed 1 --tle 0 --json --mark 0 --replay $S/xr_stats.replay26 2>$S/xr_stats.err >/dev/null || echo "EXIT $?"
  python3 -I -c '
import json, sys, collections
last = {}
for ln in open(sys.argv[1]):
    if ln.startswith("V3 "):
        d = json.loads(ln[3:])
        if d["team"] == "A":
            last[d["id"]] = d
c = collections.Counter()
for d in last.values():
    for k, v in (d.get("stats") or {}).items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            c[k] += v
print(sys.argv[2], sys.argv[3], "errors", sum(d["errors"] for d in last.values()), dict(sorted((k, v) for k, v in c.items() if v and any(k.startswith(p) for p in ("av_", "avoid", "rsv_", "clock", "raid", "recall", "first_", "contest", "pin_", "rep_", "places", "ld_duel_pay")))))
' $S/xr_stats.err $m $(basename $o)
done; done
