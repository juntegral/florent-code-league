#!/usr/bin/env bash
# Re-run the arg12 count scripts unchanged, in a mirror outside the repo (so the committed outputs of
# experiments/2026-11-27-arg12-count are not touched), then diff every output against the committed one.
# Usage: SCR=<scratch dir> REPLAYS=<replay dir the count used> bash experiments/2026-11-27-arg12-review/mirror_rerun.sh
set -u
REPO=/home/user/florent-code-league
M="$SCR/mirror"
rm -rf "$M"; mkdir -p "$M/experiments"
for d in ops tools bots rules harness loop maps docs; do ln -s "$REPO/$d" "$M/$d"; done
for d in "$REPO"/experiments/*/; do b=$(basename "$d"); [ "$b" = 2026-11-27-arg12-count ] || ln -s "$d" "$M/experiments/$b"; done
W="$M/experiments/2026-11-27-arg12-count"; mkdir -p "$W"
cp "$REPO"/experiments/2026-11-27-arg12-count/*.py "$W/"
cd "$M"
export FLORENT_SCRATCH="$REPLAYS"
for s in inventory count tables topside offkind minedeath minedetect cull bands; do
  out="$W/${s}_log.txt"; [ "$s" = tables ] && out="$W/tables.md"
  python3 -I "experiments/2026-11-27-arg12-count/$s.py" > "$out" 2>"$W/${s}.err" || echo "EXIT $? $s"
done
for f in inventory_log.txt count_log.txt tables.md topside_log.txt offkind_log.txt minedeath_log.txt minedetect_log.txt cull_log.txt bands_log.txt games.json; do
  if cmp -s "$W/$f" "$REPO/experiments/2026-11-27-arg12-count/$f"; then echo "same  $f"; else echo "DIFF  $f"; diff "$REPO/experiments/2026-11-27-arg12-count/$f" "$W/$f" | head -20; fi
done
