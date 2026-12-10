#!/usr/bin/env bash
# Run one match without gradle (so several can run in parallel) and write OUT/log.txt + OUT/replay.bc26.
# Usage: tools/match.sh TEAM_A TEAM_B MAP OUTDIR      (run tools/setup.sh and compile first)
# The JVM flags and -D properties mirror the scaffold's runJavaLocal task (scaffold/build.gradle).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SC="$ROOT/scaffold"
A="$1"; B="$2"; MAP="$3"; OUT="$4"
mkdir -p "$OUT"
CLS="$SC/build/classes"
start=$(date +%s.%N)
set +e
java -cp "$(cat "$SC/.runtime-classpath")" \
  --add-opens=java.base/jdk.internal.misc=ALL-UNNAMED --add-opens=java.base/jdk.internal.math=ALL-UNNAMED \
  --add-opens=java.base/jdk.internal.util=ALL-UNNAMED --add-opens=java.base/jdk.internal.access=ALL-UNNAMED \
  --add-opens=java.base/sun.security.action=ALL-UNNAMED \
  -Dbc.server.wait-for-client=false -Dbc.server.mode=headless -Dbc.server.map-path="$SC/maps" \
  -Dbc.server.robot-player-to-system-out=true -Dbc.server.debug=false -Dbc.engine.debug-methods=false \
  -Dbc.engine.enable-profiler=false -Dbc.engine.show-indicators=true \
  -Dbc.game.team-a="$A" -Dbc.game.team-b="$B" -Dbc.game.team-a.language=java -Dbc.game.team-b.language=java \
  -Dbc.game.team-a.url="$CLS" -Dbc.game.team-b.url="$CLS" \
  -Dbc.game.team-a.package="$A" -Dbc.game.team-b.package="$B" \
  -Dbc.game.maps="$MAP" -Dbc.server.validate-maps=true -Dbc.server.alternate-order=false \
  -Dbc.server.save-file="$OUT/replay.bc26" \
  battlecode.server.Main -c=- > "$OUT/log.txt" 2>&1
rc=$?
set -e
end=$(date +%s.%N)
printf '{"a":"%s","b":"%s","map":"%s","exit":%d,"wall_s":%.2f}\n' "$A" "$B" "$MAP" "$rc" "$(echo "$end - $start" | bc)" > "$OUT/run.json"
exit $rc
