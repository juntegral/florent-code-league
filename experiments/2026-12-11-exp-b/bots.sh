#!/bin/bash
# Rebuild the exp-b bot folders from their commits (git archive) + the archetype opponents (bots/arch/mk.py) into $1.
set -e
OUT=$1; ROOT=$(cd "$(dirname "$0")/../.." && pwd); cd "$ROOT"
mkdir -p "$OUT/opp"; python3 -I bots/arch/mk.py "$OUT/opp" >/dev/null
for nv in L2:163eac4a L1:2b07c639 L0:3d6f7a68 L3:fec678c0 D1:72c3a477 D2:d03ef336; do
  n=${nv%%:*}; c=${nv##*:}; rm -rf "$OUT/$n"; mkdir -p "$OUT/$n"
  git archive $c experiments/2026-12-11-exp-b/bot | tar -x -C "$OUT/$n" --strip-components=3
done
for o in v75 rusht cutt spiker sentry fasteco; do ln -sfn "$OUT/opp/$o" "$OUT/$o"; done
