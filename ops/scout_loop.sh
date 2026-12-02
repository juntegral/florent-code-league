#!/bin/bash
# Scout tickets at the maximum rate (user ruling 2026-11-26: "최대로 다 쓰는게 좋아").
# Every free slot of the 5-per-20-minutes window goes to a dissect ticket: our ACTIVE bot (never changes the activation)
# against an opponent's latest submission (no pin) on the seven readable maps. Expectation: docs/scout-expect-2026-11-26.md.
# Targets: teams within our rank +-8 and the top 10 (from the newest loop/ladder snapshot), round robin.
# Yields while a verdict batch (experiments/*-send/send.sh) runs. Commits ops/challenges.jsonl at most once an hour.
# No model tokens: shell + ops/challenge.py only. Log: $SCOUT_LOG (default scratch).
cd /home/user/florent-code-league
S=${FLORENT_SCRATCH:-/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent}
mkdir -p "$S"
LOG=${SCOUT_LOG:-$S/scout_loop.log}
IDX=$S/scout_idx
ALLMAPS=(senja oresund fano dovre hallands tjorn heimaey sognefjord aland andoya gotland varanger lofoten samso inari)  # 2026-11-29: whole rotation; 7 per ticket, rotating
# 2026-12-01 (self-check: verify changed cells before stacking): ops/verify_maps.txt, if present and non-empty, replaces the rotation.
[ -s ops/verify_maps.txt ] && read -r -a ALLMAPS < ops/verify_maps.txt
NM=${#ALLMAPS[@]}
EXP=docs/scout-expect-2026-11-26.md
last_commit=0
last_tfw=0
targets() {
  python3 -I - <<'PY'
import glob, json
lad = sorted(glob.glob("loop/ladder/*-ladder.json"))[-1]
teams = json.load(open(lad))["teams"]
us = json.load(open("ops/config.json"))["our_team_id"]
r = [t["rank"] for t in teams if t["team_id"] == us]
r = r[0] if r else 20
# User 2026-11-29: study only the top 7 of the ladder.
pick = [t for t in teams if t["team_id"] != us and not t.get("ladder_banned") and t["rank"] <= 7]
pick.sort(key=lambda t: (abs(t["rank"] - r) > 8, t["rank"]))
# User 2026-11-29: progress = a map we lost to an opponent before is now won. Opponents with an open loss
# (ops/rechallenge.txt from ops/flips.py) that the active version has not met yet go first.
import os
act = json.load(open("ops/state.json")).get("expected_active")
met = set()
for l in open("ops/challenges.jsonl"):
    try:
        c = json.loads(l)
    except ValueError:
        continue
    if c.get("our_version_at_send") == act and c.get("outcome") == "sent":
        met.add(c.get("team_id"))
first = []
if os.path.exists("ops/rechallenge.txt"):
    for l in open("ops/rechallenge.txt"):
        if "|" in l:
            tid, nm = l.strip().split("|", 1)
            if tid not in met and tid != us and tid in {t["team_id"] for t in pick}:
                first.append({"team_id": tid, "team_name": nm})
ids = {t["team_id"] for t in first}
pick = first + [t for t in pick if t["team_id"] not in ids]
for t in pick:
    print("%s|%s" % (t["team_id"], t["team_name"].replace("|", "/")))
PY
}
while true; do
  if pgrep -f "experiments/.*-send/send.sh" >/dev/null; then sleep 300; continue; fi
  mapfile -t T < <(targets)
  n=${#T[@]}
  if [ "$n" -eq 0 ]; then echo "$(date -u +%FT%T) no targets" >> "$LOG"; sleep 600; continue; fi
  i=$(cat "$IDX" 2>/dev/null || echo 0); i=$(( i % n ))
  IFS='|' read TID NAME <<< "${T[$i]}"
  k=$(cat "$S/scout_mapk" 2>/dev/null || echo 0); MAPS=$(for j in 0 1 2 3 4 5 6; do echo -n "${ALLMAPS[$(( (k*7+j) % NM ))]},"; done); MAPS=${MAPS%,}
  # 2026-12-01 main: drop this opponent's held-out (opponent, map) pairs instead of refusing the whole ticket (since the
  # verify_maps list held samso / inari, every ticket to Merch / O(1) / Pantheon / Fable was refused: no data after v69).
  MAPS=$(python3 -I - "$TID" "$MAPS" <<'PY'
import json, sys
tid, maps = sys.argv[1], sys.argv[2].split(",")
held = set()
for name, s in json.load(open("ops/gauntlets.json"))["sets"].items():
    if name.endswith("_holdout") or "band_b" in name:
        for e in s.get("entries", []):
            if e.get("team_id") == tid:
                held.update(e.get("maps", []))
print(",".join(m for m in maps if m not in held))
PY
)
  [ -z "$MAPS" ] && { echo $(( i + 1 )) > "$IDX"; sleep 30; continue; }
  out=$(timeout 300 python3 -I ops/challenge.py dissect --team-id "$TID" --team "$NAME" --maps $MAPS --expect $EXP 2>&1)
  echo "$out" | grep -q "sent " && echo $(( (k + 1) % NM )) > "$S/scout_mapk"
  echo "$(date -u +%FT%T) [$i/$n] $NAME :: $(echo "$out" | tr '\n' ' ' | cut -c1-220)" >> "$LOG"
  if echo "$out" | grep -q "sent "; then
    echo $(( i + 1 )) > "$IDX"; sleep 20     # user 2026-12-02 20:1x: use every ticket in one go (burst), then rest
  elif echo "$out" | grep -q "0 free slots"; then
    sleep 2700                                # user 2026-12-02: one burst per ~45 min (spam complaint)
  else
    echo $(( i + 1 )) > "$IDX"; sleep 30      # refused (held-out pair, platform error): next target
  fi
  now=$(date +%s)
  # 2026-12-01: TF build-order watch (ops/tf_watch.py), once per 20-minute window; a failure or hang never stops the loop.
  if [ $(( now - last_tfw )) -ge 1200 ]; then
    last_tfw=$now
    tfw=$(timeout 600 python3 -I ops/tf_watch.py --minv 79 2>&1 | tail -12) || true
    [ -n "$tfw" ] && echo "$(date -u +%FT%T) tf_watch :: $(echo "$tfw" | tr '\n' ' ' | cut -c1-300)" >> "$LOG"
  fi
  if [ $(( now - last_commit )) -ge 3600 ] && ! git diff --quiet -- ops/challenges.jsonl; then
    for k in 1 2 3 4 5 6; do [ -e .git/index.lock ] || break; sleep 10; done
    git -c user.name=juntegral -c user.email=jun0829park@gmail.com commit -qm "Scout tickets: ledger update" -- ops/challenges.jsonl >> "$LOG" 2>&1 \
      && git push -q origin HEAD >> "$LOG" 2>&1
    last_commit=$now
  fi
done
