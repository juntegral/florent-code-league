#!/usr/bin/env bash
# Clone the pinned official scaffold into mit27/scaffold, set the final engine/client versions,
# link our packages into it (src/m27 and test/m27 stay the single source of truth), and build.
# Usage: tools/setup.sh            (idempotent)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
lock() { sed -n "s/^$1=//p" "$ROOT/SCAFFOLD.lock"; }
SC="$ROOT/scaffold"
if [ ! -d "$SC/.git" ]; then
  GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 "$(lock repo)" "$SC"
fi
git -C "$SC" fetch --depth 1 origin "$(lock commit)" 2>/dev/null || true
git -C "$SC" checkout -q "$(lock commit)"
printf '%s' "$(lock engine)" > "$SC/engine_version.txt"
printf '%s' "$(lock client)" > "$SC/client_version.txt"
for d in src test; do
  for p in "$ROOT/$d"/*/; do
    name="$(basename "$p")"; ln -sfn "../../$d/$name" "$SC/$d/$name"
  done
done
# Test-only bots (fixtures) are generated, not linked: see tools/snapshot.sh and tools/check_parts.sh.
(cd "$SC" && ./gradlew build --no-daemon -q 2>&1 | grep -v '^Picked up' || true)
# Record the runtime classpath once, so matches can run in parallel without gradle locks.
cat > "$ROOT/scaffold/.cp.gradle" <<'G'
allprojects { tasks.register('printCp') { doLast { println sourceSets.main.runtimeClasspath.asPath } } }
G
(cd "$SC" && ./gradlew --no-daemon -q -I .cp.gradle printCp 2>/dev/null | grep -v '^Picked up' | tail -1) > "$SC/.runtime-classpath"
echo "scaffold ready: $(git -C "$SC" rev-parse --short HEAD) engine=$(cat "$SC/engine_version.txt") client=$(cat "$SC/client_version.txt")"
