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
MAPS=senja,oresund,fano,dovre,hallands,tjorn,heimaey
EXP=docs/scout-expect-2026-11-26.md
last_commit=0
targets() {
  python3 -I - <<'PY'
import glob, json
lad = sorted(glob.glob("loop/ladder/*-ladder.json"))[-1]
teams = json.load(open(lad))["teams"]
us = json.load(open("ops/config.json"))["our_team_id"]
r = [t["rank"] for t in teams if t["team_id"] == us]
r = r[0] if r else 20
pick = [t for t in teams if t["team_id"] != us and not t.get("ladder_banned") and (abs(t["rank"] - r) <= 8 or t["rank"] <= 10)]
pick.sort(key=lambda t: (abs(t["rank"] - r) > 8, t["rank"]))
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
  out=$(timeout 300 python3 -I ops/challenge.py dissect --team-id "$TID" --team "$NAME" --maps $MAPS --expect $EXP 2>&1)
  echo "$(date -u +%FT%T) [$i/$n] $NAME :: $(echo "$out" | tr '\n' ' ' | cut -c1-220)" >> "$LOG"
  if echo "$out" | grep -q "sent "; then
    echo $(( i + 1 )) > "$IDX"; sleep 5
  elif echo "$out" | grep -q "0 free slots"; then
    sleep 240
  else
    echo $(( i + 1 )) > "$IDX"; sleep 30      # refused (held-out pair, platform error): next target
  fi
  now=$(date +%s)
  if [ $(( now - last_commit )) -ge 3600 ] && ! git diff --quiet -- ops/challenges.jsonl; then
    for k in 1 2 3 4 5 6; do [ -e .git/index.lock ] || break; sleep 10; done
    git -c user.name=juntegral -c user.email=jun0829park@gmail.com commit -qm "Scout tickets: ledger update" -- ops/challenges.jsonl >> "$LOG" 2>&1 \
      && git push -q origin HEAD >> "$LOG" 2>&1
    last_commit=$now
  fi
done
